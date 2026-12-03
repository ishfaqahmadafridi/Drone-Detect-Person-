"""The follow mission's state machine. Runs only on the autopilot thread.

Ground:  BLOCKED -> WAITING -> FINGERPRINT -> (take off)          (ground_phase.py)
Air:     TAKING_OFF -> SEARCHING <-> VERIFYING -> FOLLOWING <-> REACQUIRING -> LANDING -> WAITING  (air_phase.py)

Every outward action that takes control (connect, take off) re-checks `still_auto()` right
before it runs, so an operator switching to Manual mid-step is never overridden.
"""
from app.core.constants import FLIGHT_STATE_AIRBORNE, FLIGHT_STATE_UNKNOWN, VIEW_AERIAL, VIEW_GROUND
from app.schemas.autopilot import AutopilotPhase as Phase
from app.services.autopilot import messages
from app.services.autopilot.air_phase import AirPhase
from app.services.autopilot.ground_phase import GroundPhase
from app.services.autopilot.identity_check import IdentityCheck
from app.services.autopilot.readiness import readiness_checks
from app.services.autopilot.wall_target import WallTarget

AIRBORNE_PHASES = frozenset({Phase.TAKING_OFF, Phase.SEARCHING, Phase.VERIFYING,
                             Phase.FOLLOWING, Phase.REACQUIRING, Phase.LANDING})
CHANNELS = (VIEW_GROUND, VIEW_AERIAL)


class Mission(GroundPhase, AirPhase):
    def __init__(self, config, link, sessions, reid, feeds, holds, state, log, still_auto, clock):
        self.config = config
        self.log = log
        self.link = link
        self._sessions = sessions
        self._reid = reid
        self.feeds = feeds
        self.holds = holds
        self.state = state
        self._still_auto = still_auto
        self._clock = clock
        self.target = WallTarget(sessions, state)
        self.identity = IdentityCheck(config, reid, state, log)
        self.engaged = False
        self._reset_mission()

    def _reset_mission(self):
        self.target.reset()
        self._locked_id = None
        self._cooldown_until = 0.0
        self._next_prepare = 0.0
        self._search_since = 0.0
        self._last_seen = 0.0
        self._checked_ids = set()
        self.identity.reset()

    # -- Lifecycle -------------------------------------------------------------------------------
    def engage(self, now):
        self.log.start()
        self.log.record("auto_on")
        self.engaged = True
        self._next_prepare = 0.0
        self.state.set_phase(Phase.BLOCKED, now)

    def disengage(self):
        """Stop moving and hand control back. Never lands: the operator decides what happens next."""
        try:
            if self.link.owns():
                if self.link.status().flight_state == FLIGHT_STATE_AIRBORNE:
                    self.state.append_message(messages.HANDOVER)
                self.link.release()
            self._drop_target()
        finally:
            self.holds.release_all()
            self.feeds.clear()
            self._reset_mission()
            self.state.reset()
            self.engaged = False
            self.log.record("auto_off")
            self.log.stop()

    # -- One step --------------------------------------------------------------------------------
    def step(self, now):
        self.holds.sync(CHANNELS)
        status = self.link.status()
        owns = self.link.owns()
        checks = readiness_checks(
            status, owns,
            drone_camera_live=self._feed(VIEW_AERIAL, now) is not None,
            wall_camera_live=self._feed(VIEW_GROUND, now) is not None,
            matching_available=self._reid.available,
            min_takeoff_battery=self.link.controller.config.min_takeoff_battery)
        self.state.set_checks(checks)
        phase = self.state.phase
        if phase not in AIRBORNE_PHASES:
            return self._ground(now, phase, status, checks, owns)
        if not owns or status.flight_state == FLIGHT_STATE_UNKNOWN:
            raise RuntimeError(messages.STATE_UNKNOWN)
        if status.flight_state != FLIGHT_STATE_AIRBORNE:
            return self._end_attempt(now, messages.LANDED, exclude=True)
        return self._fly(now, phase, status, checks)

    # -- Identity --------------------------------------------------------------------------------
    def _lock_on(self, now, match):
        self._locked_id = match.track_id
        self._last_seen = now
        self.state.set_lock(match.track_id, match.similarity)
        self.state.set_phase(Phase.FOLLOWING, now, "")

    # -- Mission bookkeeping ---------------------------------------------------------------------
    def _start_search(self, now):
        self._search_since = now
        self._checked_ids = set()
        self.identity.reset()
        self.state.set_phase(Phase.SEARCHING, now)

    def _land(self, now, reason):
        self.state.set_phase(Phase.LANDING, now, reason)
        self.link.land()
        self._end_attempt(self._clock(), reason, exclude=True)

    def _end_attempt(self, now, message, exclude):
        """Back to waiting after a cool-down; `exclude` means never chase this person again."""
        self._cooldown_until = now + self.config.retrigger_cooldown_seconds
        self._drop_target(exclude)
        self.state.set_phase(Phase.WAITING, now, message)

    def _drop_target(self, exclude=False):
        self.target.drop(exclude)
        self._locked_id = None
        self.identity.reset()

    def _feed(self, channel, now, max_age=None):
        return self.feeds.latest(channel, now, self.config.feed_stale_seconds if max_age is None else max_age)
