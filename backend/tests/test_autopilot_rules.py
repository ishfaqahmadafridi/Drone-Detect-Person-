"""Auto mode decision rules: follow control, identity confirmation and target choice."""
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

from app.schemas.drone import DroneControlAxes
from app.services.autopilot.follow_controller import follow_axes
from app.services.autopilot.target_rule import choose_ground_target
from app.services.autopilot.verifier import MatchVerifier
from app.services.reid.matching import rank_gallery
from tests.support.autopilot_rig import CONFIG, H, W, box, match


# -- Follow controller ----------------------------------------------------------------------------
def test_centred_person_at_target_distance_means_hover():
    assert follow_axes(box(W / 2, CONFIG.target_box_height), W, H, CONFIG) == DroneControlAxes()


def test_person_left_moves_left_and_far_person_moves_forward():
    axes = follow_axes(box(W * 0.25, 0.2), W, H, CONFIG)
    assert axes.left_right < 0 and axes.forward_back > 0 and axes.up_down == 0


def test_person_right_and_close_moves_right_and_back():
    axes = follow_axes(box(W * 0.75, 0.6), W, H, CONFIG)
    assert axes.left_right > 0 and axes.forward_back < 0


def test_never_moves_forward_when_person_is_too_close_and_power_is_capped():
    config = replace(CONFIG, target_box_height=0.5, max_box_height=0.6, max_power=10)
    axes = follow_axes(box(W, 0.95), W, H, config)
    assert axes.forward_back <= 0
    assert max(abs(axes.left_right), abs(axes.forward_back), abs(axes.yaw)) <= 10


def test_turns_only_near_the_frame_edge():
    assert follow_axes(box(W * 0.6, CONFIG.target_box_height), W, H, CONFIG).yaw == 0
    assert follow_axes(box(W * 0.95, CONFIG.target_box_height), W, H, CONFIG).yaw > 0


def test_invalid_frame_size_is_neutral():
    assert follow_axes([0, 0, 10, 10], 0, 0, CONFIG) == DroneControlAxes()


# -- Identity confirmation ------------------------------------------------------------------------
def test_lock_needs_repeated_wins():
    verifier = MatchVerifier(CONFIG)
    ranked = [match("a", 4, 0.8), match("b", 5, 0.5)]
    assert verifier.check(ranked, {4, 5}) is None
    assert verifier.check(ranked, {4, 5}).track_id == 4


@pytest.mark.parametrize("ranked,visible", [
    ([match("a", 4, CONFIG.min_similarity - 0.01)], {4}),                      # below the limit
    ([match("a", 4, 0.8), match("b", 5, 0.8 - CONFIG.min_margin / 2)], {4, 5}),  # no clear winner
    ([match("a", 4, 0.8), match("b", 5, 0.3)], {5}),                          # best is out of view
])
def test_never_locks_on_weak_ambiguous_or_unseen_matches(ranked, visible):
    verifier = MatchVerifier(CONFIG)
    assert all(verifier.check(ranked, visible) is None for _ in range(CONFIG.confirm_window + 1))


def test_alternating_winners_do_not_lock():
    verifier = MatchVerifier(replace(CONFIG, confirm_window=3, confirm_required=2))
    a, b = [match("a", 4, 0.8), match("b", 5, 0.5)], [match("b", 5, 0.8), match("a", 4, 0.5)]
    assert verifier.check(a, {4, 5}) is None
    assert verifier.check(b, {4, 5}) is None
    assert verifier.check(a, {4, 5}).track_key == "a"  # 2 of the last 3 checks


def test_rank_gallery_orders_and_clamps():
    ref = SimpleNamespace(embedding=np.array([1.0, 0.0]))
    track = lambda key, tid, vec: SimpleNamespace(key=key, track_id=tid, embedding=np.array(vec), embedding_image="",
                                                 embedding_frame_idx=0, embedding_seen_at=0.0)
    ranked = rank_gallery(ref, [track("low", 2, [0.0, 1.0]), track("high", 9, [1.0, 0.0]), track("bad", 3, [1.0, 0, 0])])
    assert [m.track_key for m in ranked] == ["high", "low"]
    assert ranked[0].similarity == 1.0


# -- Target choice --------------------------------------------------------------------------------
def test_operator_choice_wins_then_first_seen_person():
    people = [{"id": 7}, {"id": 3}, {"id": None}, {"id": 12}]
    assert choose_ground_target(people, [12], set()) == 12
    assert choose_ground_target(people, [99], set()) == 3
    assert choose_ground_target(people, [], {3}) == 7
    assert choose_ground_target([], [], set()) is None
