"""Auto mode service: the operator's mode switch, the mission thread, and the public API.

The wall camera finds a person, the drone takes off, searches, confirms the same person with
X-TFCLIP and follows them. The mission logic lives in `mission.py`; this module only decides
*whether* it runs.

Concurrency contract
--------------------
* One mission thread makes every decision and is the only sender of flight commands.
  HTTP requests only change the requested mode, or send EMERGENCY (which must never wait).
* Frame observers run inside a channel's frame lock and only write to `FeedBoard`, which
  never calls out, so no lock is ever taken in the opposite order.
* Switching to Manual returns only after the mission has let go of the drone and cameras,
  so the operator's Connect that follows is never refused as a second owner.

Safety
------
* Turning on Auto is the operator's approval. Manual is the default after every restart.
* Any unexpected failure lands the drone if it is flying and returns to Manual mode.
"""
import logging
import threading
import time

from fastapi import HTTPException

from app.core.config import AutopilotConfig, WORKER_SHUTDOWN_SECONDS
from app.core.constants import FLIGHT_MODE_AUTO, FLIGHT_MODE_MANUAL
from app.services.autopilot import messages
from app.services.autopilot.drone_link import DroneLink
from app.services.autopilot.feeds import FeedBoard, StreamHolds
from app.services.autopilot.flight_log import FlightLog
from app.services.autopilot.mission import Mission
from app.services.autopilot.state import MissionState
from app.services.autopilot.wiring import (
    Lazy, default_controller, default_reid, default_sessions, default_start_video,
)

logger = logging.getLogger(__name__)


class AutopilotService:
    def __init__(self, config=None, controller=None, sessions=None, reid=None, start_video=None,
                 clock=time.monotonic, background=True):
        self.config = config or AutopilotConfig()
        self._clock = clock
        self._background = background
        self._lock = threading.Lock()
        self._mode = FLIGHT_MODE_MANUAL
        self._wake = threading.Event()
        self._stop = threading.Event()
        self._released = threading.Event()  # Set while the mission holds no drone or camera.
        self._released.set()
        self._thread = None
        sessions = sessions or default_sessions
        self.log = FlightLog(self.config.log_enabled, self.config.log_dir, clock)
        self.state = MissionState(self.log)
        self.feeds = FeedBoard(clock)
        self.link = DroneLink(controller or Lazy(default_controller), start_video or default_start_video, self.log)
        self.mission = Mission(self.config, self.link, sessions, reid or Lazy(default_reid), self.feeds,
                               StreamHolds(sessions), self.state, self.log, still_auto=self._is_auto, clock=clock)

    # -- Public API ------------------------------------------------------------------------------
    @property
    def mode(self):
        with self._lock:
            return self._mode

    def _is_auto(self):
        return self.mode == FLIGHT_MODE_AUTO

    def observe(self, channel, frame, detections, source_type):
        """Frame-thread hook (inside the channel's frame lock): store only, never call out."""
        if self._is_auto():
            self.feeds.put(channel, frame, detections, source_type)

    def set_mode(self, mode):
        """Idempotent. Manual returns once the mission has released the drone (or the timeout)."""
        with self._lock:
            changed, self._mode = mode != self._mode, mode
            if changed and mode == FLIGHT_MODE_AUTO:
                self._released.clear()  # Held from now on, even before the thread's first step.
        if changed:
            self.log.record("mode", mode=mode)
            self.state.set_message("")
            self._ensure_thread()
            self._wake.set()
        if mode == FLIGHT_MODE_MANUAL and self._thread_alive():
            self._released.wait(self.config.handover_timeout_seconds)
        return self.status()

    def emergency(self):
        """Motors off now, from the request thread. Auto stops even if the stop cannot be sent."""
        self._set_mode_quietly(FLIGHT_MODE_MANUAL)
        if not self.link.owns():
            raise HTTPException(409, messages.NOT_OWNER)
        self.link.emergency()
        self.state.set_message(messages.EMERGENCY)
        return self.status()

    def status(self):
        return self.state.snapshot(self.mode)

    def tick(self):
        """One mission step. Public so tests can drive the state machine deterministically."""
        try:
            if not self._is_auto():
                if self.mission.engaged:
                    self._disengage()
                else:
                    self._released.set()  # Auto never engaged, so there is nothing to hand back.
                return
            now = self._clock()
            if not self.mission.engaged:
                self.mission.engage(now)
            self.mission.step(now)
        except Exception as exc:
            detail = exc.detail if isinstance(exc, HTTPException) else str(exc)
            if not isinstance(exc, HTTPException):
                logger.exception("Autopilot step failed")
            self._fault(detail)

    def close(self):
        self._stop.set()
        self._set_mode_quietly(FLIGHT_MODE_MANUAL)
        if self._thread is not None:
            self._thread.join(timeout=WORKER_SHUTDOWN_SECONDS)
        self.mission.holds.release_all()

    # -- Internals -------------------------------------------------------------------------------
    def _set_mode_quietly(self, mode):
        with self._lock:
            self._mode = mode
        self._wake.set()

    def _thread_alive(self):
        return self._thread is not None and self._thread.is_alive()

    def _ensure_thread(self):
        if not self._background or self._stop.is_set():
            return  # Tests drive `tick()` themselves.
        with self._lock:
            if self._thread_alive():
                return
            self._thread = threading.Thread(target=self._run, daemon=True, name="autopilot")
            self._thread.start()

    def _run(self):
        while not self._stop.is_set():
            self._wake.clear()  # Before the step: a mode change during it then wakes the next one at once.
            self.tick()
            self._wake.wait(self.config.tick_seconds)

    def _disengage(self):
        try:
            self.mission.disengage()
        except Exception:
            logger.exception("Autopilot cleanup failed")
        finally:
            self._released.set()

    def _fault(self, detail):
        """Unexpected failure: land if flying, then hand control back to the operator."""
        with self._lock:
            was_auto, self._mode = self._mode == FLIGHT_MODE_AUTO, FLIGHT_MODE_MANUAL
        if not was_auto:
            return  # The operator already stopped Auto (Manual or EMERGENCY); keep their outcome.
        self.log.record("fault", detail=detail)
        try:
            self.link.land_if_flying()
        except Exception:
            logger.exception("Autopilot could not land after a failure")
        self.state.set_message(messages.STOPPED.format(detail))
        self._disengage()


autopilot_service = AutopilotService()
