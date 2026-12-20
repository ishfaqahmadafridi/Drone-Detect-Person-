"""
Stream Connection Prober Service: Validates link reachability and formats stream paths.

Decoupled service layer for probing wired/wireless CCTV and mobile phone RTSP/HTTP endpoints
without interfering with the primary computer vision processing loop.
"""

import base64
import contextlib
import logging
import re
import socket
import time
import urllib.parse
from typing import Optional, Tuple

from app.core.config import CAMERA_PROBE_TIMEOUT_SECONDS
from app.core.constants import (
    HTTP_DEFAULT_PORT, MOBILE_CAMERA_DEFAULT_PORT, PROBE_HANDSHAKE_TIMEOUT_SECONDS, PROBE_RECV_BYTES,
    PROBE_USER_AGENT, RTSP_DEFAULT_PORT, SYNTHETIC_PROBE_LATENCY_MS, SYNTHETIC_PROBE_URL,
)
from app.schemas.config import StreamSourceRequest, StreamTestConnectionResponse

logger = logging.getLogger(__name__)
_STATUS_LINE = re.compile(rb"(?:RTSP|HTTP)/1\.[01] (\d{3})")


def _protocol_for(req: StreamSourceRequest, port: Optional[int]) -> str:
    """The one rule that decides whether a request speaks HTTP or RTSP."""
    return "http" if req.source_type == "http" or (req.device_type == "mobile_phone" and port != RTSP_DEFAULT_PORT) else "rtsp"


def _status_code(chunk: bytes) -> Optional[int]:
    match = _STATUS_LINE.search(chunk or b"")
    return int(match.group(1)) if match else None


class StreamConnectionProberService:
    """
    Handles URI synthesis and non-blocking TCP socket diagnostics for external stream sources.
    """

    def __init__(self, default_timeout_s: float = CAMERA_PROBE_TIMEOUT_SECONDS) -> None:
        self.default_timeout_s = default_timeout_s

    def build_effective_stream_path(self, req: StreamSourceRequest) -> str:
        """
        Synthesize full authenticated RTSP or HTTP URI from structured or raw request fields.
        """
        if req.source_path and req.source_path.strip():
            return req.source_path.strip()

        if req.host and req.host.strip():
            auth = ""
            if req.username and req.username.strip():
                u = req.username.strip()
                auth = f"{u}:{req.password}@" if req.password else f"{u}@"
            port = f":{req.port}" if req.port else ""
            path = f"/{req.stream_path.lstrip('/')}" if req.stream_path else ""
            return f"{_protocol_for(req, req.port)}://{auth}{req.host.strip()}{port}{path}"

        return ""

    @staticmethod
    def _resolve_target(req: StreamSourceRequest, effective_url: str) -> Tuple[Optional[str], Optional[int]]:
        """Host and port from the structured fields, else from the effective URL."""
        if req.host or not effective_url:
            return req.host, req.port
        try:
            parsed = urllib.parse.urlparse(effective_url)
            return parsed.hostname, parsed.port or (RTSP_DEFAULT_PORT if parsed.scheme == "rtsp" else HTTP_DEFAULT_PORT)
        except ValueError:
            return None, req.port

    @staticmethod
    def _rtsp_handshake(sock: socket.socket, host: str, port: int, effective_url: str, latency: float) -> Tuple[bool, str]:
        url = effective_url or f"rtsp://{host}:{port}/live"
        sock.sendall((
            f"DESCRIBE {url} RTSP/1.0\r\nCSeq: 1\r\nUser-Agent: {PROBE_USER_AGENT}\r\n"
            f"Accept: application/sdp\r\n\r\n"
        ).encode("utf-8"))
        code = _status_code(sock.recv(PROBE_RECV_BYTES))
        if code == 200:
            return True, f"RTSP stream verified & online ({latency}ms)"
        if code == 401:
            return False, f"Camera reached at {host}:{port}, but RTSP authentication failed (401 Unauthorized). Check credentials."
        if code == 404:
            return False, f"Camera reached at {host}:{port}, but stream path not found (404 Not Found)."
        return True, f"Verified link to {host}:{port} ({latency}ms)"

    @staticmethod
    def _http_handshake(sock: socket.socket, req: StreamSourceRequest, host: str, port: int, latency: float) -> Tuple[bool, str]:
        path = f"/{req.stream_path.lstrip('/')}" if req.stream_path else "/"
        auth_line = ""
        if req.username:
            token = base64.b64encode(f"{req.username}:{req.password or ''}".encode("utf-8")).decode("ascii")
            auth_line = f"Authorization: Basic {token}\r\n"
        sock.sendall((
            f"HEAD {path} HTTP/1.1\r\nHost: {host}:{port}\r\nUser-Agent: {PROBE_USER_AGENT}\r\n"
            f"{auth_line}Connection: close\r\n\r\n"
        ).encode("utf-8"))
        code = _status_code(sock.recv(PROBE_RECV_BYTES))
        if code == 200:
            return True, f"HTTP phone camera feed verified ({latency}ms)"
        if code == 401:
            return False, "HTTP server reached, but authentication required (401 Unauthorized)."
        if code == 404:
            return False, f"HTTP server reached, but path '{path}' returned 404 Not Found."
        return True, f"Verified link to {host}:{port} ({latency}ms)"

    def _verify_application_layer(self, sock: socket.socket, req: StreamSourceRequest, host: str, port: int,
                                  effective_url: str, latency: float) -> Tuple[bool, str]:
        """Protocol check on an open TCP link; a device that stays silent still counts as reachable."""
        try:
            sock.settimeout(PROBE_HANDSHAKE_TIMEOUT_SECONDS)
            if _protocol_for(req, port) == "rtsp":
                return self._rtsp_handshake(sock, host, port, effective_url, latency)
            return self._http_handshake(sock, req, host, port, latency)
        except Exception:
            # Device accepts the TCP connection but does not answer the raw text handshake immediately.
            logger.debug("Application-layer handshake got no answer from %s:%s", host, port, exc_info=True)
            return True, f"Verified link to {host}:{port} ({latency}ms)"

    def probe_connection(self, req: StreamSourceRequest) -> StreamTestConnectionResponse:
        """
        Probe TCP link connectivity and report roundtrip socket latency.
        """
        effective_url = self.build_effective_stream_path(req)

        # Synthetic source is always local and ready
        if not effective_url and req.source_type == "synthetic":
            return StreamTestConnectionResponse(
                success=True,
                latency_ms=SYNTHETIC_PROBE_LATENCY_MS,
                message="Synthetic Procedural UAV/CCTV simulation engine ready",
                effective_url=SYNTHETIC_PROBE_URL,
            )

        host, port = self._resolve_target(req, effective_url)
        if not host:
            return StreamTestConnectionResponse(
                success=False,
                message="No valid target host or IP provided for stream verification",
                effective_url=effective_url,
            )

        target_port = port if port else (RTSP_DEFAULT_PORT if req.source_type == "rtsp" else MOBILE_CAMERA_DEFAULT_PORT)
        start_time = time.time()

        def response(success: bool, message: str) -> StreamTestConnectionResponse:
            return StreamTestConnectionResponse(
                success=success, latency_ms=round((time.time() - start_time) * 1000, 1),
                message=message, effective_url=effective_url,
            )

        try:
            with contextlib.closing(socket.socket(socket.AF_INET, socket.SOCK_STREAM)) as sock:
                sock.settimeout(self.default_timeout_s)
                result = sock.connect_ex((host, target_port))
                if result != 0:
                    return response(False, f"Target {host}:{target_port} unreachable or port closed (error code {result})")
                latency = round((time.time() - start_time) * 1000, 1)
                success, message = self._verify_application_layer(sock, req, host, target_port, effective_url, latency)
                return StreamTestConnectionResponse(
                    success=success, latency_ms=latency, message=message, effective_url=effective_url,
                )
        except Exception as exc:
            return response(False, f"Network error probing {host}:{target_port}: {str(exc)}")


# Singleton service instance
stream_connection_service = StreamConnectionProberService()
