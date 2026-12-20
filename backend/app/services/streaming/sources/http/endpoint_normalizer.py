"""
HTTP Endpoint Normalizer: Sanitizes camera stream URLs and extracts Basic Auth headers.
"""

import base64
import logging
from urllib.parse import urlparse
from typing import Optional

logger = logging.getLogger(__name__)


class HttpEndpointNormalizer:
    """
    Handles URI parsing, credentials extraction, and IP Webcam / DroidCam / MJPEG endpoint routing.
    """

    @staticmethod
    def extract_auth_header(url: str) -> Optional[str]:
        """Extract HTTP Basic Auth header if username and password are embedded in the URL."""
        try:
            parsed = urlparse(url)
            if parsed.username:
                user = parsed.username
                pwd = parsed.password or ""
                token = base64.b64encode(f"{user}:{pwd}".encode("utf-8")).decode("ascii")
                return f"Basic {token}"
        except Exception:
            logger.debug("Could not read credentials from the stream URL", exc_info=True)
        return None

    @staticmethod
    def normalize_snapshot_url(url: str) -> str:
        """
        Normalizes Android IP Webcam, DroidCam, and standard MJPEG stream endpoints to snapshot endpoints.
        """
        parsed = urlparse(url)
        netloc = parsed.netloc
        clean_base = f"{parsed.scheme}://{netloc}"
        if parsed.path and parsed.path.endswith((".jpg", ".jpeg")):
            return url
        if "/video" in parsed.path:
            return f"{clean_base}/shot.jpg"
        return f"{url.rstrip('/')}/shot.jpg"
