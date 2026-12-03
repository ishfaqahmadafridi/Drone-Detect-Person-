"""What the API reports about the mission. Thread-safe; written by the mission thread."""
import os
import threading

from app.core.constants import FLIGHT_MODE_AUTO
from app.schemas.autopilot import AutopilotCheck, AutopilotPhase as Phase, AutopilotStatus


class MissionState:
    def __init__(self, log):
        self._log = log
        self._lock = threading.Lock()
        self._phase = Phase.OFF
        self._since = 0.0
        self._message = ""
        self._checks = {}
        self._target = self._locked = self._similarity = None

    @property
    def phase(self):
        with self._lock:
            return self._phase

    @property
    def since(self):
        """When the current phase started."""
        with self._lock:
            return self._since

    def set_phase(self, phase, now, message=None) -> None:
        with self._lock:
            changed = phase != self._phase
            if changed:
                self._since = now
            self._phase = phase
            if message is not None:
                self._message = message
        if changed:
            self._log.record("phase", phase=phase, message=message or "")

    def restart_phase_clock(self, now) -> None:
        with self._lock:
            self._since = now

    def set_message(self, message) -> None:
        with self._lock:
            self._message = message
        if message:
            self._log.record("message", message=message)

    def append_message(self, message) -> None:
        with self._lock:
            self._message = f"{self._message} {message}".strip()

    def set_checks(self, checks) -> None:
        with self._lock:
            self._checks = dict(checks)
        self._log.record_change("checks", "checks", **{key.value: ok for key, ok in checks.items()})

    def set_target(self, target=None, locked=None, similarity=None) -> None:
        with self._lock:
            self._target, self._locked, self._similarity = target, locked, similarity
        self._log.record_change("target", "wall_target", ground_track_id=target)

    def set_lock(self, locked, similarity) -> None:
        with self._lock:
            self._locked, self._similarity = locked, similarity
        self._log.record("locked", drone_track_id=locked, similarity=similarity)

    def set_similarity(self, similarity) -> None:
        with self._lock:
            self._similarity = similarity

    def reset(self) -> None:
        """Back to Manual; the last message stays so the operator can read why."""
        with self._lock:
            self._phase, self._checks = Phase.OFF, {}
            self._target = self._locked = self._similarity = None

    def snapshot(self, mode) -> AutopilotStatus:
        log_path = self._log.path  # Read before taking our lock: never hold both.
        with self._lock:
            auto = mode == FLIGHT_MODE_AUTO
            # Between the switch and the mission's first step, Auto is still getting ready.
            phase = Phase.BLOCKED if auto and self._phase == Phase.OFF else self._phase
            return AutopilotStatus(
                mode=mode, phase=phase, message=self._message,
                checks=[AutopilotCheck(key=key, ok=ok) for key, ok in self._checks.items()] if auto else [],
                ground_target_id=self._target, locked_track_id=self._locked, similarity=self._similarity,
                log_file=os.path.basename(log_path) if log_path else None)
