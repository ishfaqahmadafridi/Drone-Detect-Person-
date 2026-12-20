"""
Pydantic schemas for Tello manual control, telemetry and legacy mission commands.
"""

from typing import Optional
from pydantic import BaseModel, Field
from typing import Literal
from uuid import UUID


class DroneControlAxes(BaseModel):
    left_right: int = Field(0, ge=-100, le=100, strict=True)
    forward_back: int = Field(0, ge=-100, le=100, strict=True)
    up_down: int = Field(0, ge=-100, le=100, strict=True)
    yaw: int = Field(0, ge=-100, le=100, strict=True)


class DroneControlInput(BaseModel):
    session_id: UUID
    sequence: int = Field(..., ge=0, strict=True)
    axes: DroneControlAxes = Field(default_factory=DroneControlAxes)
    follow_heartbeat: bool = Field(False, strict=True)


class DroneControlSession(BaseModel):
    session_id: UUID


class DroneControlConnect(DroneControlSession):
    confirmed_landed: bool = Field(False, strict=True)


class DroneFollowRequest(DroneControlSession):
    sequence: int = Field(..., ge=0, strict=True)
    target_key: Optional[str] = Field(None, min_length=1, max_length=100)
    reid_target_key: Optional[str] = Field(None, min_length=1, max_length=100)
    reid_track_key: Optional[str] = Field(None, min_length=1, max_length=100)


class DroneFollowTarget(BaseModel):
    target_key: str
    track_id: int
    confidence: float
    followable: bool = True  # False: listed for the operator but too uncertain to steer the aircraft.
    reid_target_key: Optional[str] = None
    reid_track_key: Optional[str] = None
    ground_track_id: Optional[int] = None
    similarity: Optional[float] = None


class DroneFollowAvailability(BaseModel):
    """Why the follow list is empty, so the operator is told the real reason."""
    available: bool
    reason: Optional[Literal["source_not_live", "no_fresh_frames"]] = None


class DroneFollowStatus(BaseModel):
    state: Literal["off", "following", "stopped"] = "off"
    target_id: Optional[int] = None
    reason: str = "Manual control selected."


class DroneControlAction(DroneControlSession):
    action: Literal["takeoff", "land", "hover"]


class DroneTelemetry(BaseModel):
    """Latest Tello state broadcast (UDP 8890). Fields are None if the firmware omits them."""
    battery_percent: Optional[int] = None
    height_cm: Optional[int] = None
    temperature_high_c: Optional[int] = None
    age_s: float
    fresh: bool


class DroneControlStatus(BaseModel):
    mode: Literal["simulation", "tello"]
    connected: bool
    flight_state: Literal["landed", "airborne", "unknown"]
    axes: DroneControlAxes
    input_expired: bool
    error: str
    telemetry: Optional[DroneTelemetry] = None
    control_mode: Literal["manual", "autonomous"] = "manual"
    follow: DroneFollowStatus = Field(default_factory=DroneFollowStatus)

class DroneVideoStatus(BaseModel):
    requested: bool
    receiving: bool
    message: str


class DroneCommandRequest(BaseModel):
    action: str = Field(..., description="takeoff, land, patrol, hover, rtl, connect_webcam, connect_drone")
    target_altitude: Optional[float] = Field(None, ge=0.0, le=500.0)

class DroneCommandResponse(BaseModel):
    success: bool
    message: str
    flight_state: str
    altitude_m: float
    battery_percent: int
