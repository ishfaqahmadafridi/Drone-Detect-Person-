"""Mission steps while the drone is flying: climb, search, verify, follow and reacquire.

Mixed into `Mission`; runs only on the autopilot thread.
"""
from app.core.constants import VIEW_AERIAL
from app.schemas.autopilot import AutopilotCheckKey as Check, AutopilotPhase as Phase
from app.schemas.drone import DroneControlAxes
from app.services.autopilot import messages
from app.services.autopilot.drone_link import HOVER, fresh_telemetry
from app.services.autopilot.follow_controller import follow_axes


class AirPhase:
    def _fly(self, now, phase, status, checks):
        telemetry = fresh_telemetry(status)
        battery = telemetry.battery_percent if telemetry else None
        self.log.record_change("telemetry", "drone_readings", battery_percent=battery,
                               height_cm=telemetry.height_cm if telemetry else None)
        if battery is not None and battery <= self.config.land_battery_percent:
            return self._land(now, messages.BATTERY_LOW)
        if not checks.get(Check.DRONE_CAMERA):
            return self._land(now, messages.CAMERA_LOST)
        handler = {
            Phase.TAKING_OFF: self._climb,
            Phase.SEARCHING: self._search,
            Phase.VERIFYING: self._search,
            Phase.FOLLOWING: self._follow,
            Phase.REACQUIRING: self._reacquire,
        }.get(phase)
        if handler is not None:
            handler(now, phase, telemetry)

    def _climb(self, now, phase, telemetry):
        height = telemetry.height_cm if telemetry else None
        if (height is not None and height >= self.config.search_height_cm) or \
                now - self.state.since >= self.config.climb_timeout_seconds:
            self.link.send(HOVER)
            self._start_search(now)
        else:
            self.link.send(DroneControlAxes(up_down=self.config.climb_power))

    def _search(self, now, phase, telemetry):
        aerial = self._feed(VIEW_AERIAL, now)
        visible = aerial.ids if aerial else set()
        match = self.identity.confirm(self.target.track_id, aerial)
        if match is not None:
            return self._lock_on(now, match)
        if now - self._search_since >= self.config.search_timeout_seconds:
            return self._land(now, messages.NOT_FOUND)
        if phase == Phase.SEARCHING:
            if visible - self._checked_ids:
                self.link.send(HOVER)  # Hold still so the new people can be checked.
                self.state.set_phase(Phase.VERIFYING, now)
            else:
                self.link.send(DroneControlAxes(yaw=self.config.search_yaw_power))
            return
        self.link.send(HOVER)
        if not visible or now - self.state.since >= self.config.verify_timeout_seconds:
            self._checked_ids |= visible  # Not them: keep turning past these people.
            self.state.set_phase(Phase.SEARCHING, now)

    def _follow(self, now, phase, telemetry):
        recent = self._feed(VIEW_AERIAL, now, self.config.lost_seconds)
        person = recent.find(self._locked_id) if recent else None
        if person is not None:
            self._last_seen = now
            return self.link.send(follow_axes(person["bbox"], recent.width, recent.height, self.config))
        self.link.send(HOVER)
        if now - self._last_seen >= self.config.lost_seconds:
            self.identity.reset()
            self.state.set_phase(Phase.REACQUIRING, now)

    def _reacquire(self, now, phase, telemetry):
        self.link.send(HOVER)
        recent = self._feed(VIEW_AERIAL, now, self.config.lost_seconds)
        if recent is not None and recent.find(self._locked_id) is not None:
            self._last_seen = now
            return self.state.set_phase(Phase.FOLLOWING, now)
        match = self.identity.confirm(self.target.track_id, self._feed(VIEW_AERIAL, now))
        if match is not None:
            return self._lock_on(now, match)
        if now - self.state.since >= self.config.reacquire_seconds:
            self._land(now, messages.LOST)
