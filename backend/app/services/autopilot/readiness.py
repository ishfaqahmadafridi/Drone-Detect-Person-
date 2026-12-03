"""Pre-flight checks Auto mode needs before it may take off (and keep needing in the air)."""
from app.core.constants import DRONE_CONTROL_MODE_TELLO, FLIGHT_STATE_AIRBORNE, FLIGHT_STATE_UNKNOWN
from app.schemas.autopilot import AutopilotCheckKey as Check
from app.services.autopilot.drone_link import fresh_telemetry

# A failing check of these kinds is fixed by (re)connecting the drone or its camera.
SELF_REPAIRABLE = frozenset({Check.DRONE, Check.DRONE_CAMERA})


def readiness_checks(status, owns, drone_camera_live, wall_camera_live, matching_available, min_takeoff_battery):
    telemetry = fresh_telemetry(status)
    battery = telemetry.battery_percent if telemetry else None
    airborne = status.flight_state == FLIGHT_STATE_AIRBORNE
    return {
        Check.DRONE: status.mode == DRONE_CONTROL_MODE_TELLO and owns and status.flight_state != FLIGHT_STATE_UNKNOWN,
        Check.DRONE_CAMERA: drone_camera_live,
        Check.WALL_CAMERA: wall_camera_live,
        Check.MATCHING: bool(matching_available),
        # In the air, low battery is handled by landing, not by this check.
        Check.BATTERY: airborne or (battery is not None and battery >= min_takeoff_battery),
    }
