"""Public contracts for the drone mode (Manual / Auto) and the automatic follow mission."""
from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, Field

FlightMode = Literal["manual", "auto"]


class AutopilotPhase(str, Enum):
    OFF = "off"                  # Manual mode: the operator flies.
    BLOCKED = "blocked"          # Auto mode, but a readiness check is failing.
    WAITING = "waiting"          # Ready; waiting for the wall camera to see a person.
    FINGERPRINT = "fingerprint"  # Collecting the person's appearance on the wall camera.
    TAKING_OFF = "taking_off"
    SEARCHING = "searching"      # Turning slowly to find people.
    VERIFYING = "verifying"      # Hovering while checking whether a seen person is the target.
    FOLLOWING = "following"
    REACQUIRING = "reacquiring"  # Target lost; hovering and looking for them again.
    LANDING = "landing"


class AutopilotCheckKey(str, Enum):
    DRONE = "drone"
    DRONE_CAMERA = "drone_camera"
    WALL_CAMERA = "wall_camera"
    MATCHING = "matching"
    BATTERY = "battery"


class AutopilotCheck(BaseModel):
    key: AutopilotCheckKey
    ok: bool


class FlightModeRequest(BaseModel):
    mode: FlightMode


class AutopilotStatus(BaseModel):
    mode: FlightMode
    phase: AutopilotPhase
    message: str = ""
    checks: list[AutopilotCheck] = Field(default_factory=list)
    ground_target_id: Optional[int] = None
    locked_track_id: Optional[int] = None
    similarity: Optional[float] = None
    # File name of this Auto session's flight log (in LOGS_DIR/autopilot), for test review.
    log_file: Optional[str] = None
