"""Changing target directions, approach/recession, capture timing and bounded acceleration."""
from dataclasses import replace

import pytest

from app.core.config import FollowControlConfig
from app.services.tracking.follow_geometry import FollowMotionController, follow_axes, limit_altitude
from app.services.tracking.kalman import AxisKalman
from app.schemas.drone import DroneControlAxes


def motion(**settings):
    return FollowMotionController(replace(FollowControlConfig(), **settings), .05)


def box(horizontal=0, apparent_height=.25):
    center = (horizontal + 1) * 500
    half = apparent_height * 500  # Vertically centred, so only the horizontal and size cases are exercised.
    return (center - 50, 500 - half, center + 50, 500 + half)


def sample(controller, at, horizontal=0, apparent_height=.25, now=None):
    return controller.update(box(horizontal, apparent_height), 1000, 1000, at, at if now is None else now)


def test_faster_sideways_motion_gets_stronger_anticipatory_turn_at_same_position():
    slow, fast = motion(acceleration=10000), motion(acceleration=10000)
    for controller in (slow, fast):
        sample(controller, 10, horizontal=0)
    slower = sample(slow, 10.2, horizontal=.15)
    faster = sample(fast, 10.05, horizontal=.15)
    assert faster.yaw > slower.yaw > 0


def test_target_reversal_changes_turn_direction_without_reselecting():
    controller = motion(acceleration=10000)
    sample(controller, 10)
    right = sample(controller, 10.1, horizontal=.25)
    left = sample(controller, 10.2, horizontal=-.25)
    assert right.yaw > 0 and left.yaw < 0


def test_receding_target_increases_forward_command_and_approach_reduces_it():
    retreating, approaching = motion(acceleration=10000), motion(acceleration=10000)
    sample(retreating, 10, apparent_height=.4)
    sample(approaching, 10, apparent_height=.2)
    away = sample(retreating, 10.1, apparent_height=.3)
    closer = sample(approaching, 10.1, apparent_height=.3)
    assert away.forward_back > closer.forward_back
    assert sample(approaching, 10.2, apparent_height=.65).forward_back < 0


def test_turn_and_advance_together_but_do_not_advance_when_target_is_at_edge():
    settings = FollowControlConfig()
    aligned = follow_axes(0, .25, settings)
    turning = follow_axes(.3, .25, settings)
    edge = follow_axes(.95, .25, settings)
    assert 0 < turning.forward_back < aligned.forward_back
    assert turning.yaw > 0
    assert edge.forward_back == 0


def test_acceleration_is_based_on_elapsed_time_not_number_of_heartbeats():
    controller = motion()
    first = sample(controller, 10)
    for _ in range(50):
        assert sample(controller, 10) == first
    next_command = sample(controller, 10.05)
    assert 0 < next_command.forward_back - first.forward_back <= controller.config.acceleration * .05 + 1


def test_repeated_sender_ticks_do_not_reestimate_target_velocity():
    controller = motion(acceleration=10000)
    sample(controller, 10)
    sample(controller, 10.1, horizontal=.2)
    velocity = controller.velocity
    sample(controller, 10.1, horizontal=.2, now=10.2)
    assert controller.velocity == velocity


def test_stopping_or_switching_target_clears_motion_history():
    controller = motion(acceleration=10000)
    sample(controller, 10)
    sample(controller, 10.1, horizontal=.3)
    assert controller.velocity[0] > 0
    controller.reset()
    fresh = sample(controller, 11, apparent_height=.45)
    assert controller.velocity == (0, 0, 0)
    assert not any(fresh.model_dump().values())


@pytest.mark.parametrize("settings", [{"max_speed": 0}, {"max_speed": 101}, {"acceleration": 0},
                                     {"yaw_gain": float("nan")}, {"prediction_seconds": 1},
                                     {"kalman_measurement_noise": 0}, {"forward_alignment_limit": .01},
                                     {"lateral_gain": -1}, {"vertical_deadband": 0}, {"min_height_cm": 300}])
def test_invalid_motion_settings_are_rejected(settings):
    with pytest.raises(ValueError):
        replace(FollowControlConfig(), **settings)


def test_person_off_to_one_side_gets_a_matching_sideways_slide():
    settings = FollowControlConfig()
    right, left = follow_axes(.4, .45, settings), follow_axes(-.4, .45, settings)
    assert right.left_right > 0 > left.left_right and right.yaw > 0 > left.yaw
    assert follow_axes(.05, .45, settings).left_right == 0  # Inside the dead zone.
    assert follow_axes(.4, .45, replace(settings, lateral_gain=0)).left_right == 0  # Gain 0 switches the axis off.


def test_person_below_centre_descends_and_above_centre_climbs():
    settings = FollowControlConfig()
    assert follow_axes(0, .45, settings, vertical=.5).up_down < 0
    assert follow_axes(0, .45, settings, vertical=-.5).up_down > 0
    assert follow_axes(0, .45, settings, vertical=.05).up_down == 0
    assert follow_axes(0, .45, replace(settings, vertical_gain=0), vertical=.5).up_down == 0


@pytest.mark.parametrize("height,climb,expected", [
    (150, 20, 20), (150, -20, -20),      # Inside the band: untouched.
    (250, 20, 0), (260, 20, 0),          # At or above the ceiling: no more climbing.
    (80, -20, 0), (60, -20, 0),          # At or below the floor: no more descending.
    (250, -20, -20), (80, 20, 20),       # But moving back into the band is allowed.
    (None, 20, 0), (None, -20, 0),       # Unknown height: never change altitude.
])
def test_altitude_is_kept_inside_the_follow_band(height, climb, expected):
    limited = limit_altitude(DroneControlAxes(up_down=climb, yaw=7), height, FollowControlConfig())
    assert limited.up_down == expected and limited.yaw == 7


def test_kalman_smooths_jitter_around_a_still_position():
    kalman, estimates = AxisKalman(.5, .03, 1.5), []
    for index in range(40):
        estimates.append(kalman.update(.3 + (.04 if index % 2 else -.04), .1 if index else None)[0])
    assert max(abs(value - .3) for value in estimates[-10:]) < .03  # Tighter than the raw ±0.04 jitter.
    assert abs(kalman.velocity) < .2


def test_kalman_recovers_a_steady_velocity():
    kalman = AxisKalman(.5, .03, 1.5)
    for index in range(30):
        kalman.update(.02 * index, .1 if index else None)  # 0.2 image units per second.
    assert kalman.velocity == pytest.approx(.2, abs=.03)
    assert kalman.position == pytest.approx(.02 * 29, abs=.02)


def test_follow_filters_a_noisy_box_more_than_the_raw_measurement():
    controller = motion(acceleration=10000)
    raw, filtered = [], []
    for index in range(30):
        jitter = .05 if index % 2 else -.05
        raw.append(jitter)
        sample(controller, 10 + index * .1, horizontal=jitter)
        filtered.append(controller.filters[0].position)
    assert max(abs(value) for value in filtered[-10:]) < max(abs(value) for value in raw[-10:])
