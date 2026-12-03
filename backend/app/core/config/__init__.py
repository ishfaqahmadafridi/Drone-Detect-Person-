"""Application settings, read once from the environment (`.env`) and grouped by topic.

Each topic lives in its own module (drone, autopilot, streaming, detection, reid, server). This package re-exports every name, so `from app.core.config import X` keeps
working everywhere. The environment is loaded here first, before any topic module reads it.
"""
from app.core.env import load_environment

load_environment()

from app.core.device import get_optimal_device  # noqa: E402
from app.core.env import AERIAL_MODEL_NAME, GROUND_MODEL_NAME, load_env_file  # noqa: E402
from app.core.paths import (  # noqa: E402
    BASE_DIR, DATABASE_PATH, DEFAULT_ZONE_NORMALIZED, LOGS_DIR, OUTPUT_DIR, RECORDINGS_DIR, ROOT_DIR,
    RUNS_DIR, SNAPSHOTS_DIR, SYNTHETIC_VIDEO_PATH, UPLOADS_DIR, ensure_storage_directories,
)

ensure_storage_directories()

from app.core.config.autopilot import AutopilotConfig  # noqa: E402
from app.core.config.detection import (  # noqa: E402
    AERIAL_DETECTION_PROFILE, DETECTION_RUNTIME, INFERENCE_DEFAULT_PROFILES, INFERENCE_PROFILE_OVERRIDES,
    DetectionConfig,
)
from app.core.config.drone import (  # noqa: E402
    TELLO_VIDEO_HOST, TELLO_VIDEO_PORT, TELLO_VIDEO_STALE_SECONDS, TELLO_VIDEO_TIMEOUT_MS, TELLO_VIDEO_URL,
    TelloControlConfig,
)
from app.core.config.reid import ReIDConfig  # noqa: E402
from app.core.config.server import (  # noqa: E402
    API_HOST, API_PORT, API_RELOAD, CAMERA_FLEET, CAMERA_PROBE_TIMEOUT_SECONDS, DB_BUSY_TIMEOUT_MS,
    DB_CONNECTION_TIMEOUT_SECONDS, REID_PROCESS_SHUTDOWN_SECONDS, VIDEO_UPLOAD_CHUNK_BYTES,
    VIDEO_UPLOAD_EXTENSIONS, VIDEO_UPLOAD_MAX_BYTES, WORKER_SHUTDOWN_SECONDS, WS_TELEMETRY_INTERVAL_SECONDS,
)
from app.core.config.streaming import (  # noqa: E402
    BLOCKED_WEBCAM_DEVICE, DEFAULT_VIDEO_FPS, DEVICE_CAPTURE_BUFFER_SIZE, DEVICE_READ_RETRY_SECONDS,
    DEVICE_RTSP_TIMEOUT_US, FPS_WINDOW_SECONDS,
    PREVIEW_MAX_EDGE, SELECTION_TIMEOUT_SECONDS, SIMULATION_HEIGHT, SIMULATION_INTERVAL_SECONDS,
    SIMULATION_PERSON_COUNT, SIMULATION_WIDTH, STREAM_ASYNC_PREVIEW, STREAM_BOX_MAX_AGE_SECONDS,
    STREAM_HTTP_TIMEOUT_SECONDS, STREAM_IDLE_WAIT_SECONDS, STREAM_JPEG_QUALITY, STREAM_MAX_FRAME_WIDTH,
    STREAM_PREVIEW_FPS, STREAM_RETRY_SECONDS, STREAM_SUBSCRIBER_WAIT_SECONDS, STREAM_THROTTLE_SECONDS,
    TARGET_CLICK_MARGIN_PX, TARGET_CLICK_RADIUS_PX, VIDEO_END_BEHAVIOR, VIDEO_PLAYBACK_MODE,
)
