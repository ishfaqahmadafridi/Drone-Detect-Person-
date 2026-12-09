"""Visual following from relative image motion, never an estimate of world speed."""
import math

from app.schemas.drone import DroneControlAxes


def image_position(bbox, width, height):
    x1, y1, x2, y2 = bbox
    return ((x1 + x2) / width) - 1, (y2 - y1) / height


def follow_axes(horizontal, apparent_height, config):
    height_error = config.desired_height - apparent_height
    yaw = horizontal * config.yaw_gain if abs(horizontal) > config.horizontal_deadband else 0
    forward = height_error * config.distance_gain if abs(height_error) > config.height_deadband else 0
    # Follow through a turn; taper advancing as alignment worsens. Retreat remains available.
    alignment = max(0.0, 1 - abs(horizontal) / config.forward_alignment_limit)
    if forward > 0:
        forward *= alignment

    def bounded(value):
        return round(max(-config.max_speed, min(config.max_speed, value)))

    return DroneControlAxes(yaw=bounded(yaw), forward_back=bounded(forward))


class FollowMotionController:
    """Estimate motion only on new captured frames; ramp commands on sender ticks."""
    def __init__(self, config, send_interval):
        self.config = config
        self.send_interval = send_interval
        self.reset()

    def reset(self):
        self.previous = None
        self.velocity = (0.0, 0.0)
        self.last_output_at = None
        self.output = {"yaw": 0.0, "forward_back": 0.0}

    def update(self, bbox, width, height, captured_at, now):
        horizontal, apparent_height = image_position(bbox, width, height)
        previous = self.previous
        if previous is not None and captured_at > previous[0]:
            dt = captured_at - previous[0]
            if dt < self.config.target_timeout:
                alpha = -math.expm1(-dt / self.config.velocity_smoothing_seconds)
                measured = ((horizontal - previous[1]) / dt, (apparent_height - previous[2]) / dt)
                limit = self.config.max_image_velocity
                self.velocity = tuple(old + alpha * (max(-limit, min(limit, new)) - old)
                                      for old, new in zip(self.velocity, measured))
            else:
                self.velocity = (0.0, 0.0)
        if previous is None or captured_at > previous[0]:
            self.previous = (captured_at, horizontal, apparent_height)
        # Account for inference delay, with a short fixed upper bound. Loss never predicts indefinitely.
        horizon = min(self.config.max_prediction_seconds,
                      max(0.0, now - captured_at) + self.config.prediction_seconds)
        desired = follow_axes(
            max(-1.0, min(1.0, horizontal + self.velocity[0] * horizon)),
            max(0.0, min(1.0, apparent_height + self.velocity[1] * horizon)), self.config,
        )
        dt = self.send_interval if self.last_output_at is None else max(0.0, now - self.last_output_at)
        change = self.config.acceleration * min(dt, self.config.target_timeout)
        for axis in self.output:
            delta = getattr(desired, axis) - self.output[axis]
            self.output[axis] += max(-change, min(change, delta))
        self.last_output_at = now
        return DroneControlAxes(**{axis: round(value) for axis, value in self.output.items()})
