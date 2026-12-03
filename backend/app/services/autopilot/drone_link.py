"""The autopilot's single, owned connection to the drone controller.

Wraps the shared controller with Auto's own control session, so the mission never handles
session IDs or input sequence numbers itself.
"""
import uuid

from app.core.constants import FLIGHT_STATE_AIRBORNE, SOURCE_TYPE_TELLO, TELLO_CMD_LAND, TELLO_CMD_TAKEOFF
from app.schemas.drone import DroneControlAxes, DroneControlInput

HOVER = DroneControlAxes()


def fresh_telemetry(status):
    """The latest drone readings, or None when missing or stale."""
    telemetry = status.telemetry
    return telemetry if telemetry is not None and telemetry.fresh else None


class DroneLink:
    def __init__(self, controller, start_video, log):
        self.controller = controller
        self._log = log
        self._start_video = start_video
        self.session_id = uuid.uuid4()
        self._sequence = 0

    def status(self):
        return self.controller.status()

    def owns(self) -> bool:
        return self.controller.is_owner(self.session_id)

    def connect(self) -> None:
        """Take control. Only ever called after the operator approved Auto mode."""
        self._log.record("drone_connect")
        self.controller.connect(self.session_id, takeover=True)

    def start_camera(self, aerial_session) -> None:
        self._log.record("drone_camera_start")
        if aerial_session.source_type != SOURCE_TYPE_TELLO:
            self._start_video(self.controller, self.session_id, aerial_session)
        else:
            self.controller.start_video(self.session_id)  # Frames stopped: ask the drone again.

    def send(self, axes=HOVER) -> None:
        """Also refreshes the control lease, so nobody else can send competing movement."""
        self._log.record_change("axes", "move", left_right=axes.left_right, forward_back=axes.forward_back,
                                up_down=axes.up_down, yaw=axes.yaw)
        self._sequence += 1
        self.controller.input(DroneControlInput(session_id=self.session_id, sequence=self._sequence, axes=axes))

    def take_off(self) -> None:
        self._log.record("take_off")
        self.controller.action(self.session_id, TELLO_CMD_TAKEOFF)

    def land(self) -> None:
        self._log.record("land")
        self.controller.action(self.session_id, TELLO_CMD_LAND)

    def land_if_flying(self) -> None:
        if self.owns() and self.status().flight_state == FLIGHT_STATE_AIRBORNE:
            self.land()

    def emergency(self) -> None:
        self._log.record("emergency")
        self.controller.emergency(self.session_id)

    def release(self) -> None:
        self._log.record("release_control")
        self.controller.release(self.session_id)
