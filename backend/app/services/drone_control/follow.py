"""Latest accepted aerial detections. No additional camera or inference loop."""
import math
import threading
import time
from uuid import uuid4

from app.core.config import FollowControlConfig
from app.schemas.drone import DroneFollowAvailability, DroneFollowTarget


class FollowTargetStore:
    def __init__(self, config=None, clock=time.monotonic):
        self.config = config or FollowControlConfig()
        self.clock = clock
        self.lock = threading.RLock()
        self.steering = False
        self.reset()

    def reset(self):
        with self.lock:
            self._keys = {}
            self.identity = None
            self.source_type = None
            self.captured_at = None
            self.targets = {}
            self.width = self.height = 0

    def publish(self, payload, captured_at, identity):
        with self.lock:
            now = self.clock()
            if identity != self.identity:
                self._keys = {}  # A new source or tracker restart never inherits a person's key.
            if (identity != self.identity or self.captured_at is None or
                    captured_at - self.captured_at >= self.config.target_timeout):
                self.targets = {}
            self.identity = identity
            self.source_type = payload.get("source_type")
            self.width, self.height = payload.get("frame_width", 0), payload.get("frame_height", 0)
            self._keys = self._retained_keys(self.targets, now)
            self.targets = {}
            self.captured_at = captured_at
            if (not isinstance(self.width, (int, float)) or not isinstance(self.height, (int, float)) or
                    min(self.width, self.height) <= 0 or not 0 <= now - captured_at < self.config.target_timeout):
                return
            for person in payload.get("detections", []):
                pid, box, confidence = person.get("id"), person.get("bbox"), person.get("conf", 0)
                if (type(pid) is not int or pid < 0 or not isinstance(box, (list, tuple)) or len(box) != 4 or
                        not isinstance(confidence, (int, float)) or not math.isfinite(confidence) or
                        confidence < self.config.list_min_confidence or
                        not all(isinstance(v, (int, float)) and math.isfinite(v) for v in box)):
                    continue
                x1, y1, x2, y2 = box
                if not (0 <= x1 < x2 <= self.width and 0 <= y1 < y2 <= self.height):
                    continue
                # The same tracker id keeps its key through a short gap, so a lock can resume after a dropout.
                key = self._keys.get(pid, (None,))[0] or uuid4().hex
                self._keys[pid] = (key, now)
                self.targets[pid] = {"key": key, "bbox": tuple(box), "confidence": confidence}

    def _retained_keys(self, previous, now):
        """Keys that may be reused: seen within the loss grace, or (no grace) in the previous frame only."""
        if self.config.loss_grace <= 0:
            return {pid: self._keys[pid] for pid in previous if pid in self._keys}
        retention = self.config.loss_grace + self.config.target_timeout
        return {pid: seen for pid, seen in self._keys.items() if now - seen[1] <= retention}

    def set_steering(self, active):
        """True while the aircraft is steered from these detections; other GPU work yields to them."""
        self.steering = bool(active)

    def _valid_source(self, mode):
        # Recorded footage and fallback simulation can never steer a real aircraft.
        return self.source_type == "tello" if mode == "tello" else self.source_type in {"synthetic", "file", "tello"}

    def options(self, mode):
        with self.lock:
            if not self._valid_source(mode) or not self._fresh():
                return []
            return [DroneFollowTarget(target_key=t["key"], track_id=pid, confidence=t["confidence"],
                                      followable=self._steerable(t["confidence"], holding=False))
                    for pid, t in sorted(self.targets.items())]

    def _fresh(self):
        return self.captured_at is not None and self.clock() - self.captured_at < self.config.target_timeout

    def availability(self, mode):
        with self.lock:
            if self.source_type is not None and not self._valid_source(mode):
                return DroneFollowAvailability(available=False, reason="source_not_live")
            if not self._fresh():
                return DroneFollowAvailability(available=False, reason="no_fresh_frames")
            return DroneFollowAvailability(available=True)

    def _steerable(self, confidence, holding):
        # One rule for "may steer": a stricter bar to start, a lower one to keep an already-locked target.
        return confidence >= (self.config.hold_min_confidence if holding else self.config.min_confidence)

    def resolve(self, key, mode, holding=False):
        with self.lock:
            for option in self.options(mode):
                if option.target_key == key and self._steerable(option.confidence, holding):
                    return option.track_id, self.targets[option.track_id]["bbox"], self.width, self.height, self.captured_at
            return None


follow_target_store = FollowTargetStore()
