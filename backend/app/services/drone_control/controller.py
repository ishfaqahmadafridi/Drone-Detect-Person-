"""Single-owner latest-input controller with a bounded movement lease."""
import logging
import threading
import time
from fastapi import HTTPException
from app.core.config import TelloControlConfig
from app.core.constants import (
    FOLLOW_GIVE_UP_REASON, FOLLOW_LOST_REASON, FOLLOW_RESUMED_REASON, FOLLOW_SLOW_FRAMES_REASON, FOLLOW_SOURCE_REASON,
    TELLO_CMD_SET_BITRATE, TELLO_CMD_SET_FPS, TELLO_CMD_STREAM_ON, TELLO_CMD_TAKEOFF,
)
from app.schemas.drone import DroneControlAxes, DroneControlStatus, DroneFollowStatus
from app.services.drone_control.follow import follow_target_store
from app.services.tracking.follow_geometry import FollowMotionController, limit_altitude
from app.services.drone_control.transport import SimulatedTransport, TelloTransport


class DroneMovementController:
    def __init__(self, config=None, transport=None, clock=time.monotonic, follow_store=None):
        self.config = config or TelloControlConfig()
        self.transport = transport or (TelloTransport(self.config) if self.config.mode == "tello" else SimulatedTransport())
        self.clock = clock
        self.lock = threading.RLock()
        self.owner = None
        self.sequence = -1
        self.axes = DroneControlAxes()
        self.updated = None
        self.connected = False
        self.flight_state = "landed"
        self.error = ""
        self._stop = threading.Event()
        self._thread = None
        self._expiry_sent = False
        self._emergency_inhibit = threading.Event()
        self.follow_store = follow_store if follow_store is not None else follow_target_store
        self.follow_motion = FollowMotionController(self.follow_store.config, self.config.send_interval)
        self.follow = DroneFollowStatus()
        self.follow_key = None
        self.follow_validator = None
        self.follow_lost_at = None
        self._check_failed = False

    def _require_owner(self, session_id):
        if not self.connected or self.owner != session_id:
            raise HTTPException(409, "Connect this control session first.")

    def connect(self, session_id, confirmed_landed=False):
        with self.lock:
            if self.flight_state == "unknown" and not confirmed_landed:
                raise HTTPException(409, "Confirm the drone is physically on the ground before reconnecting.")
            if self.connected:
                if self.owner != session_id:
                    if not self._expired():
                        raise HTTPException(409, "Another operator is controlling this drone.")
                    self.owner, self.sequence = session_id, -1
                    self._stop_follow("Control ownership changed.")
                    self.axes = DroneControlAxes()
                    self._renew_lease()
                if confirmed_landed and self.flight_state == "unknown":
                    self.flight_state, self.error = "landed", ""
                    self._emergency_inhibit.clear()
                return self.status()
            try:
                self.transport.connect()
            except Exception as exc:
                self.error = str(exc)
                raise HTTPException(503, f"Tello connection failed: {exc}") from exc
            if confirmed_landed and self.flight_state == "unknown":
                self.flight_state = "landed"
            self.owner, self.sequence = session_id, -1
            self._stop_follow("Manual control selected.")
            self._emergency_inhibit.clear()
            self.connected, self.error = True, ""
            self.axes = DroneControlAxes()
            self._renew_lease()
            self._stop.clear()
            if self._thread is None or not self._thread.is_alive():
                self._thread = threading.Thread(target=self._run, name="drone-rc", daemon=True)
                self._thread.start()
            return self.status()

    def start_video(self, session_id):
        with self.lock:
            self._require_owner(session_id)
            if self.config.mode != "tello":
                raise HTTPException(409, "Real Tello video is unavailable in simulation mode.")
            if self.flight_state != "landed":
                raise HTTPException(409, "Start the camera while the drone is on the ground.")
            try:
                self.transport.command(TELLO_CMD_STREAM_ON)
                self._renew_lease()
            except Exception as exc:
                # A camera failure does not establish any change in flight state.
                raise HTTPException(503, f"Tello camera start failed: {exc}") from exc
            self._tune_video()

    def _tune_video(self):
        """Best-effort SDK 2.0 tuning; older firmware may reject it and keep its defaults."""
        for command, value in ((TELLO_CMD_SET_FPS, self.config.video_fps),
                               (TELLO_CMD_SET_BITRATE, self.config.video_bitrate)):
            if not value:
                continue
            try:
                self.transport.command(f"{command} {value}")
            except Exception as exc:
                logging.warning("Tello %s %s not applied: %s", command, value, exc)

    def input(self, request):
        with self.lock:
            self._require_owner(request.session_id)
            if request.sequence <= self.sequence:
                raise HTTPException(409, "Outdated control input rejected.")
            self.sequence = request.sequence
            if self.flight_state != "airborne" and any(request.axes.model_dump().values()):
                raise HTTPException(409, "Take off before sending movement input.")
            moving = any(request.axes.model_dump().values())
            if moving and self._emergency_inhibit.is_set():
                raise HTTPException(409, "Recover from emergency stop before sending movement.")
            if self.follow.state == "following" and self._expired():
                self._stop_follow("Operator connection expired. Restart follow explicitly.", stopped=True)
            if (not request.follow_heartbeat or moving) and (self.follow.state != "stopped" or moving):
                self._stop_follow("Manual control selected.")
            if self.follow.state != "following":
                self.axes = request.axes.model_copy()
            self._renew_lease()
            # Forward accepted input now; periodic ticks only repeat the latest axes.
            self._guarded(self.tick, lambda exc: f"Tello movement send failed: {exc}")
            return self.status()

    def _stop_follow(self, reason, stopped=False):
        if self.follow.state == "following":
            # A safety stop must be visible in the log; an operator choosing manual control is routine.
            (logging.warning if stopped else logging.info)("Autonomous follow ended: %s", reason)
        self.follow_motion.reset()
        target_id = self.follow.target_id if stopped else None
        self.follow = DroneFollowStatus(state="stopped" if stopped else "off", target_id=target_id, reason=reason)
        self.follow_key = None
        self.follow_validator = None
        self.follow_lost_at = None
        self._check_failed = False
        self.axes = DroneControlAxes()
        self.follow_store.set_steering(False)

    def set_follow(self, request, validate_target=None):
        with self.lock:
            self._require_owner(request.session_id)
            if request.sequence <= self.sequence:
                raise HTTPException(409, "Outdated control input rejected.")
            # Consume this sequence even if arming fails; older movement must not be replayed.
            self.sequence = request.sequence
            self._stop_follow("Manual control selected.")
            self._guarded(lambda: self.transport.send_rc(self.axes), lambda exc: f"Could not stop drone movement: {exc}")
            if request.target_key:
                if self._emergency_inhibit.is_set():
                    raise HTTPException(409, "Recover from emergency stop before starting follow.")
                if self.flight_state != "airborne":
                    raise HTTPException(409, "Take off manually before starting autonomous follow.")
                target = self.follow_store.resolve(request.target_key, self.config.mode)
                if target is None:
                    raise HTTPException(409, "Choose a current target from the live drone camera (or simulation).")
                if validate_target is not None:
                    validate_target(target[0])
                self.follow_key = request.target_key
                self.follow_validator = validate_target
                self.follow = DroneFollowStatus(state="following", target_id=target[0], reason="Following the confirmed aerial target.")
                self.follow_store.set_steering(True)
            self._renew_lease()
            self._guarded(self.tick, lambda exc: f"Autonomous control send failed: {exc}")
            return self.status()

    def _send_flight_action(self, action):
        self.transport.send_rc(self.axes)
        if action != "hover":
            self.transport.command(action)
            self.flight_state = "airborne" if action == "takeoff" else "landed"

    def _renew_lease(self):
        """Operator activity restarts the movement lease and re-arms the expiry notice."""
        self.updated = self.clock()
        self._expiry_sent = False

    def _guarded(self, step, failure_detail):
        """Run a transport-touching step; any failure latches the fault state and surfaces as a 503."""
        try:
            return step()
        except Exception as exc:
            self._fail(exc)
            raise HTTPException(503, failure_detail(exc)) from exc

    def _expired(self):
        return self.updated is None or self.clock() >= self.updated + self.config.input_timeout

    def tick(self):
        with self.lock:
            if not self.connected:
                return
            expired = self._expired()
            if self.follow.state == "following":
                target = self._follow_target()
                telemetry = self.transport.telemetry()
                if self._emergency_inhibit.is_set():
                    self._stop_follow("Emergency stop requested.", stopped=True)
                elif expired:
                    self._stop_follow("Operator connection expired. Restart follow explicitly.", stopped=True)
                elif self.flight_state != "airborne":
                    self._stop_follow("Aircraft is not airborne.", stopped=True)
                elif self._grounded(telemetry):
                    self._stop_follow("Aircraft reports it is on the ground. Take off manually, then start follow.", stopped=True)
                elif telemetry and telemetry.fresh and telemetry.battery_percent is not None and telemetry.battery_percent < self.config.min_takeoff_battery:
                    self._stop_follow("Low battery. Take manual control and land.", stopped=True)
                elif target is None:
                    self._hold_for_lost_target()
                else:
                    self._steer(target, telemetry)
            if expired and self._expiry_sent:
                return  # Do not indefinitely suppress the aircraft's own link-loss behavior.
            if self._emergency_inhibit.is_set():
                self.axes = DroneControlAxes()
            self.transport.send_rc(DroneControlAxes() if expired else self.axes)
            self._expiry_sent = expired

    def _follow_target(self):
        """The locked person if steerable now, else None. A failing check ends steering only, never the link."""
        target = self.follow_store.resolve(self.follow_key, self.config.mode, holding=True)
        if target is not None and self.follow_validator is not None:
            try:
                self.follow_validator(target[0])
                self._check_failed = False
            except Exception as exc:
                if not self._check_failed:  # Log the change once, not on every tick.
                    logging.warning("Follow target check failed: %s", exc)
                self._check_failed = True
                return None
        return target

    def _steer(self, target, telemetry):
        _, bbox, width, height, captured_at = target
        if self.follow_lost_at is not None:
            self.follow_lost_at = None
            self.follow = self.follow.model_copy(update={"reason": FOLLOW_RESUMED_REASON})
            self.follow_store.set_steering(True)
        axes = self.follow_motion.update(bbox, width, height, captured_at, self.clock())
        fresh = getattr(telemetry, "fresh", False)
        self.axes = limit_altitude(axes, getattr(telemetry, "height_cm", None) if fresh else None, self.follow_store.config)

    def _lost_reason(self):
        """Say why steering stopped, so slow video is not mistaken for a person who walked away."""
        reason = self.follow_store.availability(self.config.mode).reason
        return {"no_fresh_frames": FOLLOW_SLOW_FRAMES_REASON, "source_not_live": FOLLOW_SOURCE_REASON}.get(reason, FOLLOW_LOST_REASON)

    def _hold_for_lost_target(self):
        """Hover and keep the lock for the grace period; the same person resuming picks follow back up."""
        now = self.clock()
        if self.follow_lost_at is None:
            self.follow_lost_at = now
            self.follow = self.follow.model_copy(update={"reason": self._lost_reason()})
            self.follow_motion.reset()
            self.follow_store.set_steering(False)  # Nothing to steer, so ReID may use the GPU.
        if now - self.follow_lost_at >= self.follow_store.config.loss_grace:
            self._stop_follow(FOLLOW_GIVE_UP_REASON, stopped=True)
        else:
            self.axes = DroneControlAxes()

    def _grounded(self, telemetry):
        """Fresh telemetry that reads ground height contradicts the commanded flight state."""
        if not getattr(telemetry, "fresh", False):
            return False
        height = getattr(telemetry, "height_cm", None)
        return height is not None and height <= self.config.follow_grounded_height_cm

    def _run(self):
        while not self._stop.wait(self.config.send_interval):
            try:
                self.tick()
            except Exception as exc:
                with self.lock:
                    self._fail(exc)

    def _fail(self, exc):
        self._stop_follow("Drone connection lost.", stopped=True)
        self.error = str(exc)
        self.connected = False
        self.flight_state = "unknown"
        self.axes = DroneControlAxes()
        self.transport.close()
        logging.warning("Drone control connection lost: %s", exc)

    def _preflight_check(self):
        """Refuse takeoff locally so a predictable rejection never makes state unknown."""
        if self._emergency_inhibit.is_set() or self.flight_state != "landed":
            raise HTTPException(409, "Aircraft state must be confirmed landed before takeoff.")
        telemetry = self.transport.telemetry()
        battery = telemetry.battery_percent if telemetry and telemetry.fresh else None
        if battery is not None and battery < self.config.min_takeoff_battery:
            raise HTTPException(409, f"Battery {battery}% is below the {self.config.min_takeoff_battery}% takeoff minimum.")

    def action(self, session_id, action):
        with self.lock:
            self._require_owner(session_id)
            if action == TELLO_CMD_TAKEOFF:
                self._preflight_check()
            self._stop_follow("Manual flight action selected.")
            self.axes = DroneControlAxes()
            self.updated = None
            self._guarded(lambda: self._send_flight_action(action), lambda exc: (
                f"{exc}. Aircraft state is unknown; movement is disabled. "
                "Confirm the aircraft is safely on the ground before recovery. "
                "Do not retry flight commands blindly."))
            self._renew_lease()
            return self.status()

    def emergency(self, session_id):
        """Kill the motors. The datagram is sent before taking the lock so it never
        queues behind a takeoff/land that is still waiting for its acknowledgement."""
        if not self.connected or self.owner != session_id:
            raise HTTPException(409, "Connect this control session first.")
        # Inhibit follow before the emergency datagram and before waiting for a flight command lock.
        self._emergency_inhibit.set()
        self.follow_key = None
        try:
            self.transport.emergency()
        except Exception as exc:
            with self.lock:
                self._fail(exc)
            raise HTTPException(503, f"Emergency stop could not be sent: {exc}") from exc
        with self.lock:
            self._stop_follow("Emergency motor stop sent.", stopped=True)
            self.axes = DroneControlAxes()
            self.updated = None
            self.flight_state = "unknown"
            self.error = "Emergency motor stop sent. Confirm the aircraft is on the ground before reconnecting."
            logging.warning("Drone emergency motor stop sent by session %s", session_id)
            return self.status()

    def status(self):
        with self.lock:
            expired = self._expired()
            return DroneControlStatus(
                mode=self.config.mode, connected=self.connected, flight_state=self.flight_state,
                axes=DroneControlAxes() if expired else self.axes, input_expired=expired, error=self.error,
                telemetry=self.transport.telemetry() if self.connected else None,
                control_mode="autonomous" if self.follow.state == "following" else "manual",
                follow=self.follow.model_copy(),
            )

    def disconnect(self, session_id):
        with self.lock:
            self._require_owner(session_id)
            if self.flight_state != "landed":
                raise HTTPException(409, "Land and confirm the aircraft state before disconnecting.")
            try:
                self._stop_follow("Drone disconnected.")
                self.transport.send_rc(DroneControlAxes())
            finally:
                self.connected = False
                self.updated = None
                self.transport.close()
            return self.status()

    def close(self):
        self._stop.set()
        with self.lock:
            self._stop_follow("Drone controller closed.")
            try:
                if self.connected:
                    self.transport.send_rc(DroneControlAxes())
            except Exception:
                logging.exception("Could not send neutral input while closing drone control")
            finally:
                self.connected = False
                self.updated = None
                self.transport.close()


drone_movement_controller = DroneMovementController()
