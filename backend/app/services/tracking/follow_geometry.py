"""Visual following from relative image motion, never an estimate of world speed."""
from app.schemas.drone import DroneControlAxes
from app.services.tracking.kalman import AxisKalman

AXES = ("yaw", "forward_back", "left_right", "up_down")


def image_position(bbox, width, height):
    """Horizontal and vertical centre in -1..1 (right and down are positive), plus apparent height 0..1."""
    x1, y1, x2, y2 = bbox
    return ((x1 + x2) / width) - 1, ((y1 + y2) / height) - 1, (y2 - y1) / height


def follow_axes(horizontal, apparent_height, config, vertical=0.0):
    height_error = config.desired_height - apparent_height
    off_center = abs(horizontal) > config.horizontal_deadband
    yaw = horizontal * config.yaw_gain if off_center else 0
    # Sliding sideways as well as turning keeps the person centred while they cross in front of the drone.
    strafe = horizontal * config.lateral_gain if off_center else 0
    forward = height_error * config.distance_gain if abs(height_error) > config.height_deadband else 0
    # A person below the centre means the drone is too high: descend (image y grows downwards).
    climb = -vertical * config.vertical_gain if abs(vertical) > config.vertical_deadband else 0
    # Follow through a turn; taper advancing as alignment worsens. Retreat remains available.
    alignment = max(0.0, 1 - abs(horizontal) / config.forward_alignment_limit)
    if forward > 0:
        forward *= alignment

    def bounded(value):
        return round(max(-config.max_speed, min(config.max_speed, value)))

    return DroneControlAxes(yaw=bounded(yaw), forward_back=bounded(forward),
                            left_right=bounded(strafe), up_down=bounded(climb))


def limit_altitude(axes, height_cm, config):
    """Never climb above or descend below the follow band; with no fresh height reading, do not change altitude."""
    climb = axes.up_down
    if height_cm is None or (climb > 0 and height_cm >= config.max_height_cm) or (climb < 0 and height_cm <= config.min_height_cm):
        climb = 0
    return axes.model_copy(update={"up_down": climb})


class FollowMotionController:
    """Filter the person's image position on new captured frames; ramp commands on sender ticks."""
    def __init__(self, config, send_interval):
        self.config = config
        self.send_interval = send_interval
        self.filters = tuple(AxisKalman(config.kalman_process_noise, config.kalman_measurement_noise,
                                        config.max_image_velocity / 2) for _ in range(3))
        self.reset()

    def reset(self):
        for axis_filter in self.filters:
            axis_filter.reset()
        self.captured_at = None
        self.last_output_at = None
        self.output = dict.fromkeys(AXES, 0.0)

    @property
    def velocity(self):
        """Image velocity (horizontal, vertical, apparent height) per second."""
        return tuple(axis_filter.velocity for axis_filter in self.filters)

    def _track(self, measurements, captured_at):
        """Advance the filters once per new captured frame; a long gap restarts them from the new frame."""
        if self.captured_at is not None and captured_at <= self.captured_at:
            return
        gap = None if self.captured_at is None else captured_at - self.captured_at
        if gap is not None and gap >= self.config.target_timeout:
            for axis_filter in self.filters:
                axis_filter.reset()
            gap = None
        for axis_filter, measurement in zip(self.filters, measurements):
            axis_filter.update(measurement, gap)
        self.captured_at = captured_at

    def update(self, bbox, width, height, captured_at, now):
        self._track(image_position(bbox, width, height), captured_at)
        limit = self.config.max_image_velocity
        (horizontal, vertical, apparent_height) = (
            axis_filter.position + max(-limit, min(limit, axis_filter.velocity)) * self._horizon(captured_at, now)
            for axis_filter in self.filters)
        desired = follow_axes(max(-1.0, min(1.0, horizontal)), max(0.0, min(1.0, apparent_height)),
                              self.config, vertical=max(-1.0, min(1.0, vertical)))
        dt = self.send_interval if self.last_output_at is None else max(0.0, now - self.last_output_at)
        change = self.config.acceleration * min(dt, self.config.target_timeout)
        for axis in self.output:
            delta = getattr(desired, axis) - self.output[axis]
            self.output[axis] += max(-change, min(change, delta))
        self.last_output_at = now
        return DroneControlAxes(**{axis: round(value) for axis, value in self.output.items()})

    def _horizon(self, captured_at, now):
        """Account for inference delay, with a short fixed upper bound. Loss never predicts indefinitely."""
        return min(self.config.max_prediction_seconds, max(0.0, now - captured_at) + self.config.prediction_seconds)
