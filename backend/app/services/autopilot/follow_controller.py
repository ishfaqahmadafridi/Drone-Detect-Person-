"""Proportional follow control: one stick command from the locked person's box.

Horizontal error moves the drone sideways (and turns it when the person nears the frame edge);
box height stands in for distance (smaller box = further away = move forward).
"""
from app.core.config import AutopilotConfig
from app.schemas.drone import DroneControlAxes


def _outside_deadband(error: float, deadband: float) -> float:
    return 0.0 if abs(error) <= deadband else error


def _power(value: float, limit: int) -> int:
    return int(round(max(-limit, min(limit, value))))


def follow_axes(bbox, frame_width: int, frame_height: int, config: AutopilotConfig) -> DroneControlAxes:
    if frame_width <= 0 or frame_height <= 0:
        return DroneControlAxes()
    x1, y1, x2, y2 = (float(value) for value in bbox)
    # -1 at the left edge, +1 at the right edge.
    error_x = max(-1.0, min(1.0, ((x1 + x2) / 2 - frame_width / 2) / (frame_width / 2)))
    box_height = max(0.0, (y2 - y1) / frame_height)

    sideways = config.gain_x * _outside_deadband(error_x, config.deadband)
    yaw = config.gain_yaw * error_x if abs(error_x) >= config.yaw_edge else 0.0
    forward = config.gain_distance * _outside_deadband(config.target_box_height - box_height, config.deadband)
    if box_height >= config.max_box_height:
        forward = min(forward, 0.0)  # Never close in on someone who is already near.

    limit = config.max_power
    return DroneControlAxes(left_right=_power(sideways, limit), forward_back=_power(forward, limit),
                            up_down=0, yaw=_power(yaw, limit))
