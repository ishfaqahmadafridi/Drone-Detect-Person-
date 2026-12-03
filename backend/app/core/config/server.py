"""API server, uploads, websockets, database and worker shutdown settings."""
import json
import os

from app.core.constants import DEFAULT_CAMERA_FLEET

API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8000"))
API_RELOAD = os.getenv("API_RELOAD", "true").lower() == "true"
CAMERA_PROBE_TIMEOUT_SECONDS = float(os.getenv("CAMERA_PROBE_TIMEOUT_SECONDS", "2.0"))

VIDEO_UPLOAD_MAX_BYTES = int(os.getenv("VIDEO_UPLOAD_MAX_BYTES", 500 * 1024 * 1024))
VIDEO_UPLOAD_CHUNK_BYTES = 1024 * 1024
VIDEO_UPLOAD_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".webm", ".m4v"}
WORKER_SHUTDOWN_SECONDS = float(os.getenv("WORKER_SHUTDOWN_SECONDS", "3"))
REID_PROCESS_SHUTDOWN_SECONDS = float(os.getenv("REID_PROCESS_SHUTDOWN_SECONDS", "2"))
WS_TELEMETRY_INTERVAL_SECONDS = float(os.getenv("WS_TELEMETRY_INTERVAL_SECONDS", "0.12"))
DB_CONNECTION_TIMEOUT_SECONDS = float(os.getenv("DB_CONNECTION_TIMEOUT_SECONDS", "20"))
DB_BUSY_TIMEOUT_MS = int(os.getenv("DB_BUSY_TIMEOUT_MS", "10000"))

CAMERA_FLEET = json.loads(os.getenv("CAMERA_FLEET_JSON", json.dumps(DEFAULT_CAMERA_FLEET)))
