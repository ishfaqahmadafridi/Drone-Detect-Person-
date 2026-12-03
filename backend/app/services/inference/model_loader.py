"""
Model Weight Loader: Checksum integrity verification, YOLO loading, and class label validation.
"""

import hashlib
from pathlib import Path
from typing import Any, Dict, Optional

from app.core.config import DETECTION_RUNTIME
from app.core.constants import DETECTION_RUNTIME_OPENVINO
from app.services.inference.openvino_cache import OpenVinoModelCache


class ModelWeightLoader:
    """
    Safely loads YOLO checkpoints with SHA-256 digest validation and class mapping assertions.
    The verified .pt is always the source of truth; an OpenVINO copy is only an accelerator.
    """

    @staticmethod
    def _openvino_copy(view: str, model_path: Path, digest: str, runtime: str) -> Optional[Path]:
        if runtime != DETECTION_RUNTIME_OPENVINO:
            return None
        if not OpenVinoModelCache.runtime_available():
            print(f"[WARN] DETECTION_RUNTIME=openvino but the openvino package is not installed; "
                  f"using PyTorch for '{view}'. Install requirements-openvino.txt.")
            return None
        directory = OpenVinoModelCache.current_copy(model_path, digest)
        if directory is None:
            print(f"[WARN] No current OpenVINO copy of {model_path.name}; using PyTorch for '{view}'. "
                  f"Run python scripts/export_openvino.py from backend/.")
        return directory

    @staticmethod
    def verify_and_load(view: str, profile: Dict[str, Any], models_dir: Path,
                        runtime: str = DETECTION_RUNTIME) -> Any:
        model_path = models_dir / profile["filename"]
        setup_instruction = f"Run python scripts/download_models.py --view {view} from backend/."

        if not model_path.is_file():
            raise FileNotFoundError(f"Missing {view} model: {model_path.name}. {setup_instruction}")

        with model_path.open("rb") as checkpoint:
            digest = hashlib.file_digest(checkpoint, "sha256").hexdigest()
        if "sha256" in profile and digest != profile["sha256"]:
            raise ValueError(f"Checksum mismatch for {model_path.name}. {setup_instruction}")

        from ultralytics import YOLO

        accelerated = ModelWeightLoader._openvino_copy(view, model_path, digest, runtime)
        if accelerated is not None:
            print(f"[INFO] Loading OpenVINO model for view '{view}': {accelerated.name}")
            model = YOLO(str(accelerated), task="detect")
        else:
            print(f"[INFO] Loading YOLO model for view '{view}': {model_path.name}")
            model = YOLO(str(model_path))

        if "person_classes" in profile and "person_labels" in profile:
            for class_id, label in zip(profile["person_classes"], profile["person_labels"]):
                if getattr(model, "names", {}).get(class_id) != label:
                    raise ValueError(f"Unexpected person class mapping in {model_path.name}")

        return model
