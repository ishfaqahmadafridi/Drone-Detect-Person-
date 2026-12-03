"""Mission steps while the drone is on the ground: get ready, fingerprint the person, take off.

Mixed into `Mission`; runs only on the autopilot thread.
"""
from fastapi import HTTPException

from app.core.constants import (
    DRONE_CONTROL_MODE_TELLO, FLIGHT_STATE_AIRBORNE, FLIGHT_STATE_LANDED, FLIGHT_STATE_UNKNOWN, VIEW_AERIAL, VIEW_GROUND,
)
from app.schemas.autopilot import AutopilotCheckKey as Check, AutopilotPhase as Phase
from app.services.autopilot import messages
from app.services.autopilot.drone_link import HOVER
from app.services.autopilot.readiness import SELF_REPAIRABLE


class GroundPhase:
    def _ground(self, now, phase, status, checks, owns):
        missing = {key for key, ok in checks.items() if not ok}
        if owns:
            self.link.send(HOVER)  # Keep the control lease while waiting.
        if missing:
            if phase == Phase.FINGERPRINT:
                self._drop_target()
            self.state.set_phase(Phase.BLOCKED, now)
            if missing & SELF_REPAIRABLE and now >= self._next_prepare:
                self._next_prepare = now + self.config.prepare_retry_seconds
                self._prepare(owns, missing)
            return
        if phase == Phase.FINGERPRINT:
            if self.identity.fingerprint_ready(self.target.track_id):
                self._take_off(now, status)
            elif now - self.state.since >= self.config.fingerprint_timeout_seconds:
                self._end_attempt(now, messages.NO_FINGERPRINT, exclude=True)
            return
        self.state.set_phase(Phase.WAITING, now)
        if now < self._cooldown_until:
            return
        if self.target.pick(self._feed(VIEW_GROUND, now)):
            self._locked_id = None
            self.state.set_phase(Phase.FINGERPRINT, now, "")

    def _prepare(self, owns, missing):
        """Connect the drone and start its camera; failures are shown and retried later."""
        try:
            if not owns:
                if not self._still_auto():
                    return
                self.link.connect()
            status = self.link.status()
            if (Check.DRONE_CAMERA in missing and status.mode == DRONE_CONTROL_MODE_TELLO
                    and status.flight_state == FLIGHT_STATE_LANDED):
                self.link.start_camera(self._sessions(VIEW_AERIAL))
        except HTTPException as exc:
            self.state.set_message(str(exc.detail))

    def _take_off(self, now, status):
        if status.flight_state == FLIGHT_STATE_AIRBORNE:
            return self._start_search(now)  # Auto was switched on mid-flight: search from here.
        if not self._still_auto():
            return
        self.state.set_phase(Phase.TAKING_OFF, now, "")
        try:
            self.link.take_off()
        except HTTPException as exc:
            if self.link.status().flight_state == FLIGHT_STATE_UNKNOWN:
                raise
            # A refusal (e.g. battery) is not this person's fault: retry them after the cool-down.
            return self._end_attempt(now, messages.TAKEOFF_REFUSED.format(exc.detail), exclude=False)
        self.state.restart_phase_clock(self._clock())  # Climb timer starts once the drone is up.
