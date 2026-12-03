"""X-TFCLIP person matching (ReID) between the wall camera and the drone."""
import os
from dataclasses import dataclass

from app.core.constants import XTFCLIP_CHECKPOINT_SHA256
from app.core.paths import BASE_DIR, ROOT_DIR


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
