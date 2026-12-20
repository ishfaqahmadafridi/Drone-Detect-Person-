"""Constant-velocity Kalman filter for one image axis, tolerant of irregular frame times."""


class AxisKalman:
    """Smooths a noisy position and estimates its velocity; state is (position, velocity)."""

    def __init__(self, process_noise, measurement_noise, initial_velocity_std):
        self.process_noise = process_noise              # Acceleration spectral density (units^2 / s^3).
        self.measurement_var = measurement_noise ** 2   # Detector position noise, as a variance.
        self.initial_velocity_var = initial_velocity_std ** 2
        self.reset()

    def reset(self):
        self.position = self.velocity = 0.0
        self.covariance = None  # None until the first measurement.

    def update(self, measurement, dt):
        """Fold in one measurement taken `dt` seconds after the previous one."""
        if self.covariance is None:
            self.position, self.velocity = measurement, 0.0
            self.covariance = [[self.measurement_var, 0.0], [0.0, self.initial_velocity_var]]
            return self.position, self.velocity
        (p00, p01), (_, p11) = self.covariance
        q = self.process_noise
        # Predict with F = [[1, dt], [0, 1]] and white-noise acceleration.
        position = self.position + dt * self.velocity
        p00, p01, p11 = (p00 + dt * (2 * p01 + dt * p11) + q * dt ** 3 / 3,
                         p01 + dt * p11 + q * dt ** 2 / 2,
                         p11 + q * dt)
        # Correct with H = [1, 0].
        gain_position = p00 / (p00 + self.measurement_var)
        gain_velocity = p01 / (p00 + self.measurement_var)
        innovation = measurement - position
        self.position = position + gain_position * innovation
        self.velocity = self.velocity + gain_velocity * innovation
        self.covariance = [[(1 - gain_position) * p00, (1 - gain_position) * p01],
                           [(1 - gain_position) * p01, p11 - gain_velocity * p01]]
        return self.position, self.velocity
