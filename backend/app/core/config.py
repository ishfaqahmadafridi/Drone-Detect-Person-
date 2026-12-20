"""
Core Detection Configuration and Environment Settings.
Consolidates modular paths, environment parameters, hardware device selection,
ReID parameters, and detection dataclass settings.
"""

import os
import json
import math
from app.core.env import load_environment
from dataclasses import dataclass, field
from typing import List, Tuple, Optional

load_environment()

API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8000"))
API_RELOAD = os.getenv("API_RELOAD", "true").lower() == "true"
CAMERA_PROBE_TIMEOUT_SECONDS = float(os.getenv("CAMERA_PROBE_TIMEOUT_SECONDS", "2.0"))


@dataclass(frozen=True)
class TelloControlConfig:
    mode: str = os.getenv("DRONE_CONTROL_MODE", "simulation")
    host: str = os.getenv("TELLO_HOST", "192.168.10.1")
    port: int = int(os.getenv("TELLO_COMMAND_PORT", "8889"))
    local_port: int = int(os.getenv("TELLO_LOCAL_PORT", "9000"))
    command_timeout: float = float(os.getenv("TELLO_COMMAND_TIMEOUT_SECONDS", "10"))
    send_interval: float = float(os.getenv("TELLO_SEND_INTERVAL_SECONDS", "0.05"))
    input_timeout: float = float(os.getenv("TELLO_INPUT_TIMEOUT_SECONDS", "0.6"))
    # takeoff/land are acknowledged only after the manoeuvre finishes.
    flight_command_timeout: float = float(os.getenv("TELLO_FLIGHT_COMMAND_TIMEOUT_SECONDS", "20"))
    # Only the idempotent SDK-mode handshake is retried; flight commands never are.
    connect_attempts: int = int(os.getenv("TELLO_CONNECT_ATTEMPTS", "3"))
    # Minimum spacing before an acknowledged command; Tello drops commands sent too close together.
    command_gap: float = float(os.getenv("TELLO_COMMAND_GAP_SECONDS", "0.1"))
    state_port: int = int(os.getenv("TELLO_STATE_PORT", "8890"))
    state_poll_interval: float = float(os.getenv("TELLO_STATE_POLL_SECONDS", "0.5"))
    state_join_timeout: float = float(os.getenv("TELLO_STATE_JOIN_TIMEOUT_SECONDS", "1"))
    state_stale: float = float(os.getenv("TELLO_STATE_STALE_SECONDS", "2.0"))
    min_takeoff_battery: int = int(os.getenv("TELLO_MIN_TAKEOFF_BATTERY_PERCENT", "20"))
    # Autonomous follow stops when fresh telemetry reads this height or lower: the aircraft is on the ground.
    follow_grounded_height_cm: int = int(os.getenv("TELLO_FOLLOW_GROUNDED_HEIGHT_CM", "10"))
    # SDK 2.0 camera tuning, sent best-effort after streamon. Empty disables a setting.
    video_fps: str = os.getenv("TELLO_VIDEO_FPS", "middle").strip().lower()
    video_bitrate: str = os.getenv("TELLO_VIDEO_BITRATE", "").strip()

    def __post_init__(self):
        if self.mode not in {"simulation", "tello"}:
            raise ValueError("DRONE_CONTROL_MODE must be simulation or tello")
        if self.video_fps not in {"", "low", "middle", "high"}:
            raise ValueError("TELLO_VIDEO_FPS must be empty, low, middle or high")
        if self.video_bitrate not in {"", "0", "1", "2", "3", "4", "5"}:
            raise ValueError("TELLO_VIDEO_BITRATE must be empty or 0-5")
        if min(self.command_timeout, self.send_interval, self.input_timeout,
               self.flight_command_timeout, self.state_stale,
               self.state_poll_interval, self.state_join_timeout) <= 0:
            raise ValueError("Tello control timeouts must be positive")
        if self.input_timeout <= self.send_interval:
            raise ValueError("Tello input timeout must exceed send interval")
        if self.connect_attempts < 1 or self.command_gap < 0:
            raise ValueError("Tello connect attempts must be >= 1 and command gap >= 0")
        if not 0 <= self.min_takeoff_battery <= 100:
            raise ValueError("Tello minimum takeoff battery must be 0-100")
        if self.follow_grounded_height_cm < 0:
            raise ValueError("Tello follow grounded height must be >= 0")

TELLO_VIDEO_HOST = os.getenv("TELLO_VIDEO_HOST", "0.0.0.0")
TELLO_VIDEO_PORT = int(os.getenv("TELLO_VIDEO_PORT", "11111"))
TELLO_VIDEO_TIMEOUT_MS = int(os.getenv("TELLO_VIDEO_TIMEOUT_MS", "4000"))
TELLO_VIDEO_STALE_SECONDS = float(os.getenv("TELLO_VIDEO_STALE_SECONDS", "3"))
# Windows gives a UDP socket a tiny receive buffer; the Tello sends video in bursts, so a brief stall drops
# packets and the decoder shows PPS/macroblock errors. A larger kernel buffer absorbs those bursts.
TELLO_VIDEO_SOCKET_BUFFER_BYTES = int(os.getenv("TELLO_VIDEO_SOCKET_BUFFER_BYTES", str(4 * 1024 * 1024)))
if TELLO_VIDEO_SOCKET_BUFFER_BYTES <= 0:
    raise ValueError("TELLO_VIDEO_SOCKET_BUFFER_BYTES must be positive")
# FFmpeg input flags for the Tello stream: do not hold frames back for smoothing, and decode without look-ahead.
# These lower latency; packet loss then shows as brief glitches rather than a delayed picture. Empty disables.
TELLO_VIDEO_FFMPEG_OPTIONS = os.getenv("TELLO_VIDEO_FFMPEG_OPTIONS", "fflags;nobuffer|flags;low_delay").strip()
TELLO_VIDEO_URL = (f"udp://{TELLO_VIDEO_HOST}:{TELLO_VIDEO_PORT}?overrun_nonfatal=1"
                   f"&buffer_size={TELLO_VIDEO_SOCKET_BUFFER_BYTES}&timeout={TELLO_VIDEO_TIMEOUT_MS * 1000}")


@dataclass(frozen=True)
class FollowControlConfig:
    max_speed: int = int(os.getenv("FOLLOW_MAX_SPEED", "30"))
    target_timeout: float = float(os.getenv("FOLLOW_TARGET_TIMEOUT_SECONDS", "0.75"))
    min_confidence: float = float(os.getenv("FOLLOW_MIN_CONFIDENCE", "0.5"))
    list_min_confidence: float = float(os.getenv("FOLLOW_LIST_MIN_CONFIDENCE", "0.25"))
    hold_min_confidence: float = float(os.getenv("FOLLOW_HOLD_MIN_CONFIDENCE", "0.35"))
    horizontal_deadband: float = float(os.getenv("FOLLOW_HORIZONTAL_DEADBAND", "0.12"))
    height_deadband: float = float(os.getenv("FOLLOW_HEIGHT_DEADBAND", "0.05"))
    desired_height: float = float(os.getenv("FOLLOW_DESIRED_HEIGHT", "0.45"))
    yaw_gain: float = float(os.getenv("FOLLOW_YAW_GAIN", "60"))
    # Sideways slide and climb/descend keep the person centred; a gain of 0 turns that axis off.
    lateral_gain: float = float(os.getenv("FOLLOW_LATERAL_GAIN", "20"))
    vertical_gain: float = float(os.getenv("FOLLOW_VERTICAL_GAIN", "40"))
    vertical_deadband: float = float(os.getenv("FOLLOW_VERTICAL_DEADBAND", "0.15"))
    min_height_cm: int = int(os.getenv("FOLLOW_MIN_HEIGHT_CM", "80"))
    max_height_cm: int = int(os.getenv("FOLLOW_MAX_HEIGHT_CM", "250"))
    distance_gain: float = float(os.getenv("FOLLOW_DISTANCE_GAIN", "90"))
    prediction_seconds: float = float(os.getenv("FOLLOW_PREDICTION_SECONDS", "0.15"))
    max_prediction_seconds: float = float(os.getenv("FOLLOW_MAX_PREDICTION_SECONDS", "0.3"))
    # Kalman filter on the person's image position: how fast they may accelerate, and how noisy a box is (both in
    # image units; a box centre is typically good to about 3% of the frame).
    kalman_process_noise: float = float(os.getenv("FOLLOW_KALMAN_PROCESS_NOISE", "0.5"))
    kalman_measurement_noise: float = float(os.getenv("FOLLOW_KALMAN_MEASUREMENT_NOISE", "0.03"))
    max_image_velocity: float = float(os.getenv("FOLLOW_MAX_IMAGE_VELOCITY", "3"))
    acceleration: float = float(os.getenv("FOLLOW_ACCELERATION", "80"))
    forward_alignment_limit: float = float(os.getenv("FOLLOW_FORWARD_ALIGNMENT_LIMIT", "0.8"))
    # Hover and keep the lock this long after the target is lost; 0 stops follow at the first loss.
    loss_grace: float = float(os.getenv("FOLLOW_LOSS_GRACE_SECONDS", "5"))

    def __post_init__(self):
        if not all(math.isfinite(value) for value in vars(self).values()):
            raise ValueError("Follow settings must be finite")
        if not 1 <= self.max_speed <= 100 or self.target_timeout <= 0:
            raise ValueError("Follow speed must be 1-100 and target timeout must be positive")
        if not 0 < self.list_min_confidence <= self.hold_min_confidence <= self.min_confidence <= 1 or not 0 < self.desired_height < 1:
            raise ValueError("Invalid follow confidence or target height")
        if not 0 < self.horizontal_deadband < 1 or not 0 < self.height_deadband < 1:
            raise ValueError("Follow deadbands must be between zero and one")
        if min(self.yaw_gain, self.distance_gain) <= 0 or min(self.lateral_gain, self.vertical_gain) < 0:
            raise ValueError("Follow turn and distance gains must be positive; sideways and vertical gains cannot be negative")
        if not 0 < self.vertical_deadband < 1 or not 0 < self.min_height_cm < self.max_height_cm:
            raise ValueError("Follow vertical deadband must be between zero and one, and the height band must be ordered")
        if not 0 <= self.prediction_seconds <= self.max_prediction_seconds <= self.target_timeout:
            raise ValueError("Follow prediction must fit inside the target freshness window")
        if min(self.kalman_process_noise, self.kalman_measurement_noise, self.max_image_velocity, self.acceleration) <= 0:
            raise ValueError("Follow filter noise, velocity bound and acceleration must be positive")
        if self.loss_grace < 0:
            raise ValueError("Follow loss grace cannot be negative")
        if not self.horizontal_deadband < self.forward_alignment_limit <= 1:
            raise ValueError("Follow forward alignment limit must exceed the horizontal deadband")

TARGET_CLICK_MARGIN_PX = float(os.getenv("TARGET_CLICK_MARGIN_PX", "35"))
TARGET_CLICK_RADIUS_PX = float(os.getenv("TARGET_CLICK_RADIUS_PX", "80"))
DEVICE_RTSP_TIMEOUT_US = int(os.getenv("DEVICE_RTSP_TIMEOUT_US", "5000000"))
DEVICE_CAPTURE_BUFFER_SIZE = int(os.getenv("DEVICE_CAPTURE_BUFFER_SIZE", "1"))
DEVICE_READ_RETRY_SECONDS = float(os.getenv("DEVICE_READ_RETRY_SECONDS", "0.04"))

# Constants
from app.core.constants import (
    DEFAULT_ZONE_POLYGON,
    DEFAULT_CAMERA_FLEET,
    DEFAULT_CONFIDENCE_THRESHOLD,
    DEFAULT_SNAPSHOT_COOLDOWN_SECONDS,
    DEFAULT_GROUND_MODEL_NAME,
    DEFAULT_AERIAL_MODEL_NAME,
    AERIAL_DETECTION_PROFILES,
    XTFCLIP_CHECKPOINT_SHA256,
)

# Modular Path Resolution
from app.core.paths import (
    BASE_DIR,
    ROOT_DIR,
    RUNS_DIR,
    OUTPUT_DIR,
    SNAPSHOTS_DIR,
    LOGS_DIR,
    RECORDINGS_DIR,
    DATABASE_PATH,
    UPLOADS_DIR,
    SYNTHETIC_VIDEO_PATH,
    DEFAULT_ZONE_NORMALIZED,
    ensure_storage_directories,
)

# Modular Environment Variables
from app.core.env import (
    GROUND_MODEL_NAME,
    AERIAL_MODEL_NAME,
    load_env_file,
)

# Modular Hardware Device Selection
from app.core.device import get_optimal_device

# Initialize storage paths
ensure_storage_directories()

VIDEO_UPLOAD_MAX_BYTES = int(os.getenv("VIDEO_UPLOAD_MAX_BYTES", 500 * 1024 * 1024))
VIDEO_UPLOAD_CHUNK_BYTES = 1024 * 1024
VIDEO_UPLOAD_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".webm", ".m4v"}
SELECTION_TIMEOUT_SECONDS = int(os.getenv("SELECTION_TIMEOUT_SECONDS", 120))
STREAM_SUBSCRIBER_WAIT_SECONDS = 1.0
STREAM_IDLE_WAIT_SECONDS = 0.1
PREVIEW_MAX_EDGE = int(os.getenv("PREVIEW_MAX_EDGE", 1280))
DEFAULT_VIDEO_FPS = 25.0
VIDEO_PLAYBACK_MODE = os.getenv("VIDEO_PLAYBACK_MODE", "realtime")
VIDEO_END_BEHAVIOR = os.getenv("VIDEO_END_BEHAVIOR", "loop")
if VIDEO_END_BEHAVIOR not in {"hold", "loop"}:
    raise ValueError("VIDEO_END_BEHAVIOR must be hold or loop")
STREAM_ASYNC_PREVIEW = os.getenv("STREAM_ASYNC_PREVIEW", "true").lower() == "true"
# FP16 detection on CUDA: ~2.5x faster for the aerial model, which keeps follow targets fresh.
DETECTION_HALF_PRECISION = os.getenv("DETECTION_HALF_PRECISION", "true").lower() == "true"
STREAM_PREVIEW_FPS = max(1, int(os.getenv("STREAM_PREVIEW_FPS", "25")))
STREAM_BOX_MAX_AGE_SECONDS = float(os.getenv("STREAM_BOX_MAX_AGE_SECONDS", "1.0"))
STREAM_JPEG_QUALITY = int(os.getenv("STREAM_JPEG_QUALITY", "80"))
STREAM_RETRY_SECONDS = float(os.getenv("STREAM_RETRY_SECONDS", "0.04"))
STREAM_THROTTLE_SECONDS = float(os.getenv("STREAM_THROTTLE_SECONDS", "0.015"))
STREAM_HTTP_TIMEOUT_SECONDS = float(os.getenv("STREAM_HTTP_TIMEOUT_SECONDS", "2.5"))
STREAM_MAX_FRAME_WIDTH = int(os.getenv("STREAM_MAX_FRAME_WIDTH", "1280"))
SIMULATION_WIDTH = int(os.getenv("SIMULATION_WIDTH", "1280"))
SIMULATION_HEIGHT = int(os.getenv("SIMULATION_HEIGHT", "720"))
SIMULATION_PERSON_COUNT = int(os.getenv("SIMULATION_PERSON_COUNT", "4"))
SIMULATION_INTERVAL_SECONDS = float(os.getenv("SIMULATION_INTERVAL_SECONDS", "0.035"))
BLOCKED_WEBCAM_DEVICE = os.getenv("BLOCKED_WEBCAM_DEVICE", "0")
FPS_WINDOW_SECONDS = float(os.getenv("FPS_WINDOW_SECONDS", "0.5"))
WORKER_SHUTDOWN_SECONDS = float(os.getenv("WORKER_SHUTDOWN_SECONDS", "3"))
REID_PROCESS_SHUTDOWN_SECONDS = float(os.getenv("REID_PROCESS_SHUTDOWN_SECONDS", "2"))
WS_TELEMETRY_INTERVAL_SECONDS = float(os.getenv("WS_TELEMETRY_INTERVAL_SECONDS", "0.12"))
DB_CONNECTION_TIMEOUT_SECONDS = float(os.getenv("DB_CONNECTION_TIMEOUT_SECONDS", "20"))
DB_BUSY_TIMEOUT_MS = int(os.getenv("DB_BUSY_TIMEOUT_MS", "10000"))

AERIAL_DETECTION_PROFILE = os.getenv("AERIAL_DETECTION_PROFILE", "visdrone")
if AERIAL_DETECTION_PROFILE not in AERIAL_DETECTION_PROFILES:
    raise ValueError("AERIAL_DETECTION_PROFILE must be visdrone or general")


@dataclass(frozen=True)
class ReIDConfig:
    """X-TFCLIP inference on CPU or CUDA, enabled explicitly through the environment."""

    enabled: bool = os.getenv("REID_ENABLED", "false").lower() == "true"
    source_dir: str = os.getenv("REID_SOURCE_DIR", os.path.join(ROOT_DIR, ".runtime", "X-TFCLIP"))
    checkpoint: str = os.getenv("REID_CHECKPOINT", os.path.join(BASE_DIR, "models", "xtfclip.pth.tar"))
    checkpoint_sha256: str = os.getenv("REID_CHECKPOINT_SHA256", XTFCLIP_CHECKPOINT_SHA256)
    device: str = os.getenv("REID_DEVICE", "cpu")
    cpu_threads: int = int(os.getenv("REID_CPU_THREADS", "2"))
    camera_mode: str = os.getenv("REID_CAMERA_MODE", "mapped")
    # These are training-domain labels, not application track IDs. Set from checkpoint metadata.
    ground_camera_id: int = int(os.getenv("REID_GROUND_CAMERA_ID", "0"))
    aerial_camera_id: int = int(os.getenv("REID_AERIAL_CAMERA_ID", "4"))
    sequence_length: int = int(os.getenv("REID_SEQUENCE_LENGTH", "8"))
    crop_height: int = int(os.getenv("REID_CROP_HEIGHT", "288"))
    crop_width: int = int(os.getenv("REID_CROP_WIDTH", "144"))
    sample_seconds: float = float(os.getenv("REID_SAMPLE_SECONDS", "0.3"))
    update_seconds: float = float(os.getenv("REID_UPDATE_SECONDS", "2"))
    track_ttl_seconds: float = float(os.getenv("REID_TRACK_TTL_SECONDS", "120"))
    max_tracks: int = int(os.getenv("REID_MAX_TRACKS", "48"))
    max_targets: int = int(os.getenv("REID_MAX_TARGETS", "4"))
    top_k: int = int(os.getenv("REID_TOP_K", "4"))
    batch_size: int = int(os.getenv("REID_BATCH_SIZE", "1"))
    min_crop_height: int = int(os.getenv("REID_MIN_CROP_HEIGHT", "32"))
    min_crop_width: int = int(os.getenv("REID_MIN_CROP_WIDTH", "12"))
    min_detection_confidence: float = float(os.getenv("REID_MIN_DETECTION_CONFIDENCE", "0.4"))
    # Uncalibrated ranking by default. Set only after measuring same/different-person scores.
    min_similarity: float = float(os.getenv("REID_MIN_SIMILARITY", "-1"))
    worker_timeout_seconds: float = float(os.getenv("REID_WORKER_TIMEOUT_SECONDS", "180"))
    jpeg_quality: int = int(os.getenv("REID_JPEG_QUALITY", "80"))
    flip_augmentation: bool = os.getenv("REID_FLIP_AUGMENTATION", "true").lower() == "true"

    def __post_init__(self):
        if self.camera_mode not in {"neutral", "mapped"}:
            raise ValueError("REID_CAMERA_MODE must be neutral or mapped")
        if self.device != "cpu" and not self.device.startswith("cuda"):
            raise ValueError("REID_DEVICE must be cpu or cuda[:index]")
        for name in ("sequence_length", "crop_height", "crop_width", "sample_seconds", "update_seconds",
                     "track_ttl_seconds", "max_tracks", "max_targets", "batch_size", "min_crop_height",
                     "min_crop_width", "worker_timeout_seconds", "cpu_threads"):
            if getattr(self, name) <= 0:
                raise ValueError(f"REID {name} must be positive")
        if not 1 <= self.top_k <= 4:
            raise ValueError("REID_TOP_K must be between 1 and 4")
        if not -1 <= self.min_similarity <= 1 or not 0 <= self.min_detection_confidence <= 1:
            raise ValueError("Invalid ReID similarity or detection confidence")
        if not 1 <= self.jpeg_quality <= 100:
            raise ValueError("Invalid ReID JPEG quality")


@dataclass
class DetectionConfig:
    """
    Central operational configuration for detection, tracking, zoning, and alerts.
    """
    # Model parameters
    view_mode: str = "aerial"
    model_name: str = ""
    model_path_override: Optional[str] = None
    confidence_threshold: Optional[float] = None
    iou_threshold: Optional[float] = None
    target_classes: List[int] = field(default_factory=lambda: [0])  # 0 = person
    device: str = field(default_factory=get_optimal_device)
    img_size: Optional[int] = None

    # Zone intrusion
    enable_zone_intrusion: bool = True
    default_zone_normalized: List[Tuple[float, float]] = field(
        default_factory=lambda: list(DEFAULT_ZONE_POLYGON)
    )

    # Storage & Cooldown
    output_dir: str = OUTPUT_DIR
    snapshots_dir: str = SNAPSHOTS_DIR
    logs_dir: str = LOGS_DIR
    save_snapshots_on_alert: bool = True
    snapshot_cooldown_seconds: float = DEFAULT_SNAPSHOT_COOLDOWN_SECONDS

    # Visuals & Targeting
    show_hud: bool = False
    show_boxes: bool = True
    show_track_trails: bool = False
    track_trail_length: int = 30
    show_restricted_zones: bool = False
    enable_audio_alert: bool = False

    # Detection & Tracking Operational Modes
    tracking_mode: str = "auto"  # "auto" or "manual"
    selected_target_ids: List[int] = field(default_factory=list)

    def __post_init__(self):
        if not self.model_name:
            self.model_name = (
                GROUND_MODEL_NAME if self.view_mode == "ground" else AERIAL_MODEL_NAME
            )


# Default model profiles; deployment registries may override these defaults.
INFERENCE_DEFAULT_PROFILES = {
    "ground": {
        "name": "Ground View (YOLO26n Person)",
        "architecture": "YOLO26n",
        "dataset": "COCO",
        "filename": GROUND_MODEL_NAME,
        "recommended_imgsz": 640,
        "confidence": 0.35,
        "iou": 0.50,
        "person_classes": [0],
        "person_labels": ["person"],
        "tracker": "bytetrack.yaml",
        "engine": "YOLO26n + ByteTrack",
        "description": "General-purpose person detection for ground cameras and uploaded videos."
    },
    "aerial": {
        "name": "Aerial Drone View (YOLO11n VisDrone Person)",
        "architecture": "YOLO11n",
        "dataset": "VisDrone",
        "filename": AERIAL_MODEL_NAME,
        "recommended_imgsz": 640,
        "confidence": 0.25,
        "iou": 0.45,
        "person_classes": [0],
        "person_labels": ["person"],
        "tracker": "bytetrack.yaml",
        "engine": "YOLO11n + ByteTrack",
        "description": "pratap424's YOLO11n checkpoint fine-tuned on VisDrone, merging pedestrian and people into a single person class."
    }
}


INFERENCE_PROFILE_OVERRIDES = {
    view: {key: cast(os.environ[name]) for key, name, cast in (
        ("confidence", f"{view.upper()}_CONFIDENCE", float),
        ("iou", f"{view.upper()}_IOU", float),
        ("recommended_imgsz", f"{view.upper()}_IMAGE_SIZE", int),
    ) if name in os.environ} for view in ("ground", "aerial")
}

CAMERA_FLEET = json.loads(os.getenv("CAMERA_FLEET_JSON", json.dumps(DEFAULT_CAMERA_FLEET)))
