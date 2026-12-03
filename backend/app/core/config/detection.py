"""Person detection: model choice, runtime, thresholds and per-view inference profiles."""
import os
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from app.core.constants import (
    DEFAULT_SNAPSHOT_COOLDOWN_SECONDS, DEFAULT_ZONE_POLYGON, DETECTION_RUNTIME_PYTORCH, DETECTION_RUNTIMES,
)
from app.core.device import get_optimal_device
from app.core.env import AERIAL_MODEL_NAME, GROUND_MODEL_NAME
from app.core.paths import LOGS_DIR, OUTPUT_DIR, SNAPSHOTS_DIR

AERIAL_DETECTION_PROFILE = os.getenv("AERIAL_DETECTION_PROFILE", "visdrone")
if AERIAL_DETECTION_PROFILE not in {"visdrone", "general"}:
    raise ValueError("AERIAL_DETECTION_PROFILE must be visdrone or general")

# pytorch loads the verified .pt checkpoint directly. openvino loads the copy made by
# scripts/export_openvino.py (faster on Intel CPUs) and falls back to pytorch if it is missing.
DETECTION_RUNTIME = os.getenv("DETECTION_RUNTIME", DETECTION_RUNTIME_PYTORCH).lower()
if DETECTION_RUNTIME not in DETECTION_RUNTIMES:
    raise ValueError("DETECTION_RUNTIME must be pytorch or openvino")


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
