"""Auto mode: the automatic wall-camera -> drone follow mission."""
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class AutopilotConfig:
    """Automatic wall-camera -> drone follow. Box sizes and errors are fractions of the frame."""
    tick_seconds: float = float(os.getenv("FOLLOW_TICK_SECONDS", "0.1"))
    prepare_retry_seconds: float = float(os.getenv("FOLLOW_PREPARE_RETRY_SECONDS", "3"))
    # A camera counts as live only while real (non-simulated) frames keep arriving.
    feed_stale_seconds: float = float(os.getenv("FOLLOW_FEED_STALE_SECONDS", "3"))
    fingerprint_timeout_seconds: float = float(os.getenv("FOLLOW_FINGERPRINT_TIMEOUT_SECONDS", "30"))
    climb_power: int = int(os.getenv("FOLLOW_CLIMB_POWER", "40"))
    search_height_cm: int = int(os.getenv("FOLLOW_SEARCH_HEIGHT_CM", "200"))
    climb_timeout_seconds: float = float(os.getenv("FOLLOW_CLIMB_TIMEOUT_SECONDS", "6"))
    search_yaw_power: int = int(os.getenv("FOLLOW_SEARCH_YAW_POWER", "25"))
    search_timeout_seconds: float = float(os.getenv("FOLLOW_SEARCH_TIMEOUT_SECONDS", "60"))
    verify_timeout_seconds: float = float(os.getenv("FOLLOW_VERIFY_TIMEOUT_SECONDS", "15"))
    # Uncalibrated default: measure same/different-person scores on your cameras and set it.
    min_similarity: float = float(os.getenv("FOLLOW_MIN_SIMILARITY", "0.5"))
    min_margin: float = float(os.getenv("FOLLOW_MIN_MARGIN", "0.05"))
    confirm_window: int = int(os.getenv("FOLLOW_CONFIRM_WINDOW", "3"))
    confirm_required: int = int(os.getenv("FOLLOW_CONFIRM_REQUIRED", "2"))
    gain_x: float = float(os.getenv("FOLLOW_GAIN_X", "40"))
    gain_yaw: float = float(os.getenv("FOLLOW_GAIN_YAW", "40"))
    yaw_edge: float = float(os.getenv("FOLLOW_YAW_EDGE", "0.6"))
    gain_distance: float = float(os.getenv("FOLLOW_GAIN_DISTANCE", "120"))
    deadband: float = float(os.getenv("FOLLOW_DEADBAND", "0.08"))
    max_power: int = int(os.getenv("FOLLOW_MAX_POWER", "40"))
    target_box_height: float = float(os.getenv("FOLLOW_TARGET_BOX_HEIGHT", "0.45"))
    max_box_height: float = float(os.getenv("FOLLOW_MAX_BOX_HEIGHT", "0.7"))
    lost_seconds: float = float(os.getenv("FOLLOW_LOST_SECONDS", "1"))
    reacquire_seconds: float = float(os.getenv("FOLLOW_REACQUIRE_SECONDS", "10"))
    land_battery_percent: int = int(os.getenv("FOLLOW_LAND_BATTERY_PERCENT", "15"))
    retrigger_cooldown_seconds: float = float(os.getenv("FOLLOW_RETRIGGER_COOLDOWN_SECONDS", "30"))
    # Longest wait for the mission to let go when switching to Manual (covers a take-off in progress).
    handover_timeout_seconds: float = float(os.getenv("FOLLOW_HANDOVER_TIMEOUT_SECONDS", "25"))
    # One JSON-lines file per Auto session, for reviewing test flights. Empty dir = LOGS_DIR/autopilot.
    log_enabled: bool = os.getenv("FOLLOW_LOG_ENABLED", "true").lower() == "true"
    log_dir: str = os.getenv("FOLLOW_LOG_DIR", "")

    def __post_init__(self):
        if min(self.tick_seconds, self.prepare_retry_seconds, self.feed_stale_seconds,
               self.fingerprint_timeout_seconds, self.climb_timeout_seconds, self.search_timeout_seconds,
               self.verify_timeout_seconds, self.lost_seconds, self.reacquire_seconds,
               self.handover_timeout_seconds) <= 0:
            raise ValueError("FOLLOW_* durations must be positive")
        if self.retrigger_cooldown_seconds < 0 or self.search_height_cm < 0:
            raise ValueError("FOLLOW_RETRIGGER_COOLDOWN_SECONDS and FOLLOW_SEARCH_HEIGHT_CM must be >= 0")
        if not all(0 <= power <= 100 for power in (self.climb_power, self.search_yaw_power, self.max_power)):
            raise ValueError("FOLLOW_* powers must be 0-100")
        if not -1 <= self.min_similarity <= 1 or not 0 <= self.min_margin <= 2:
            raise ValueError("FOLLOW_MIN_SIMILARITY must be -1..1 and FOLLOW_MIN_MARGIN 0..2")
        if not 1 <= self.confirm_required <= self.confirm_window:
            raise ValueError("FOLLOW_CONFIRM_REQUIRED must be 1..FOLLOW_CONFIRM_WINDOW")
        if not 0 <= self.deadband < 1 or not 0 < self.yaw_edge <= 1:
            raise ValueError("FOLLOW_DEADBAND must be 0..1 and FOLLOW_YAW_EDGE 0..1")
        if not 0 < self.target_box_height < self.max_box_height <= 1:
            raise ValueError("FOLLOW_TARGET_BOX_HEIGHT must be below FOLLOW_MAX_BOX_HEIGHT (fractions of 1)")
        if not 0 <= self.land_battery_percent <= 100:
            raise ValueError("FOLLOW_LAND_BATTERY_PERCENT must be 0-100")
