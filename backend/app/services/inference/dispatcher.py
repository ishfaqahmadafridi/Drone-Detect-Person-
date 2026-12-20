"""
Multi-View Model Inference Dispatcher: Ground (CCTV) vs. Aerial (Drone/UAV) Viewpoints.
Coordinates model caching, tracker resets, and perspective switches.
"""

import threading
import weakref
from pathlib import Path
from typing import Any, Dict, Optional

from app.core.config import AERIAL_DETECTION_PROFILE
from app.core.constants import AERIAL_DETECTION_PROFILES, AERIAL_PROFILE_LABELS
from app.services.inference.profiles import (
    DEFAULT_PROFILES,
    MODELS_DIR,
    load_inference_profiles,
)
from app.services.inference.model_loader import ModelWeightLoader
from app.core.device import get_optimal_device
from app.services.inference.status_reporter import InferenceStatusReporter


# Every live inference service (global + one per isolated stream session) follows one aerial choice.
_services: "weakref.WeakSet[MultiViewInferenceService]" = weakref.WeakSet()
_runtime: Dict[str, Optional[str]] = {"aerial": None}


def aerial_options() -> Dict[str, Any]:
    active = _runtime["aerial"] or AERIAL_DETECTION_PROFILE
    options = []
    for name in AERIAL_DETECTION_PROFILES:
        profile = load_inference_profiles(name)["aerial"]
        options.append({"id": name, "label": AERIAL_PROFILE_LABELS[name], "filename": profile.get("filename", "")})
    return {"active": active, "options": options}


def set_aerial_profile_everywhere(name: str) -> bool:
    """Switch the aerial detector for every live and future stream session."""
    if name not in AERIAL_DETECTION_PROFILES:
        raise ValueError(f"Unknown aerial profile '{name}'. Expected one of {list(AERIAL_DETECTION_PROFILES)}.")
    if name == (_runtime["aerial"] or AERIAL_DETECTION_PROFILE):
        return False
    filename = load_inference_profiles(name)["aerial"]["filename"]
    if not (MODELS_DIR / filename).is_file():
        raise FileNotFoundError(f"Missing aerial model: {filename}")
    # Load into services that already hold an aerial model first; any failure leaves all unchanged.
    services = list(_services)
    loaded = [svc for svc in services if "aerial" in svc.models]
    previous = {svc: svc.aerial_profile for svc in services}
    try:
        for svc in loaded:
            svc.set_aerial_profile(name)
    except Exception:
        for svc in loaded:
            if previous[svc] != svc.aerial_profile:
                svc.set_aerial_profile(previous[svc])
        raise
    for svc in services:
        svc.set_aerial_profile(name)
    _runtime["aerial"] = name
    return True


class MultiViewInferenceService:
    """
    Manages lazy loading and active model switching across different camera perspectives.
    Supports checksum integrity verification, custom class validations, and tracker resets.
    """

    def __init__(self, device: str = "cpu"):
        self.device = device
        self.models: Dict[str, Any] = {}
        self.profiles: Dict[str, Any] = load_inference_profiles(_runtime["aerial"])
        self.lock = threading.RLock()
        self.active_view: str = "aerial"
        _services.add(self)
        self.aerial_profile: str = _runtime["aerial"] or AERIAL_DETECTION_PROFILE
        # Bumped whenever a model is hot-swapped so running detectors reload it.
        self.generation: int = 0

    def set_aerial_profile(self, name: str) -> bool:
        """Hot-swap this service's aerial detector. Returns False when it is already active."""
        if name == self.aerial_profile:
            return False
        profile = load_inference_profiles(name)["aerial"]
        model = None
        if "aerial" in self.models:
            # Load before taking the lock so running streams are not stalled by disk I/O.
            model = ModelWeightLoader.verify_and_load(view="aerial", profile=profile, models_dir=MODELS_DIR)
        with self.lock:
            self.profiles["aerial"] = profile
            if model is not None:
                self.models["aerial"] = model
            self.aerial_profile = name
            self.generation += 1
        return True

    def get_profile(self, view: str) -> Dict[str, Any]:
        if view not in self.profiles:
            raise ValueError(f"Unknown view: '{view}'. Expected ground or aerial.")
        return self.profiles[view]

    def get_status(self) -> Dict[str, Any]:
        with self.lock:
            return InferenceStatusReporter.build_status(
                profiles=self.profiles,
                loaded_models=self.models,
                active_view=self.active_view,
                device=self.device,
                models_dir=MODELS_DIR
            )

    def set_active_view(self, view: str, preload: bool = False) -> str:
        self.get_profile(view)
        with self.lock:
            if preload:
                self.get_model(view)
            self.active_view = view
            return self.active_view

    def get_model(self, view: Optional[str] = None) -> Any:
        view = view or self.active_view
        with self.lock:
            if view in self.models:
                return self.models[view]

            profile = self.get_profile(view)
            model = ModelWeightLoader.verify_and_load(
                view=view,
                profile=profile,
                models_dir=MODELS_DIR
            )
            self.models[view] = model
            return model

    def reset_tracking(self):
        """Reset internal trackers for all loaded YOLO models."""
        with self.lock:
            for model in self.models.values():
                predictor = getattr(model, "predictor", None)
                for tracker in getattr(predictor, "trackers", []):
                    tracker.reset()


# Global inference service singleton
# Report the device the detectors really use (same resolution as DetectionConfig), not the constructor default.
inference_service = MultiViewInferenceService(device=get_optimal_device())
