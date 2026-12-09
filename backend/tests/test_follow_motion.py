"""Changing target directions, approach/recession, capture timing and bounded acceleration."""
from dataclasses import replace

import pytest

from app.core.config import FollowControlConfig
from app.services.tracking.follow_geometry import FollowMotionController, follow_axes


def motion(**settings):
    return FollowMotionController(replace(FollowControlConfig(), **settings), .05)


def box(horizontal=0, apparent_height=.25):
    center = (horizontal + 1) * 500
    return (center - 50, 100, center + 50, 100 + apparent_height * 1000)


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
    assert controller.velocity == (0, 0)
    assert not any(fresh.model_dump().values())


@pytest.mark.parametrize("settings", [{"max_speed": 0}, {"max_speed": 101}, {"acceleration": 0},
                                     {"yaw_gain": float("nan")}, {"prediction_seconds": 1},
                                     {"velocity_smoothing_seconds": 0}, {"forward_alignment_limit": .01}])
def test_invalid_motion_settings_are_rejected(settings):
    with pytest.raises(ValueError):
        replace(FollowControlConfig(), **settings)
