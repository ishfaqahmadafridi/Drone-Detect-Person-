"""Auto mode: the mission state machine, mode switching and the flight log.

The state machine runs against the real DroneMovementController with a fake transport and a
fake clock, so every command it would send to the drone is observable and nothing flies.
"""
import time
from pathlib import Path
from unittest.mock import Mock
from uuid import uuid4

import numpy as np
import pytest
from fastapi import HTTPException

from app.schemas.autopilot import AutopilotCheckKey as Check, AutopilotPhase as Phase
from app.services.autopilot import messages
from tests.support.autopilot_rig import CONFIG, H, W, Rig, box


def test_manual_is_the_default_and_does_nothing():
    rig = Rig()
    assert rig.step().phase == Phase.OFF
    rig.transport.connect.assert_not_called()


def test_full_mission_follows_the_confirmed_person():
    rig = Rig()
    rig.to_following()
    rig.step(aerial=[{"id": 4, "bbox": box(W * 0.2, 0.2)}])
    rig.controller.tick()
    axes = rig.sent()
    assert axes.left_right < 0 and axes.forward_back > 0   # person far and to the left


def test_lost_person_is_reacquired_or_the_drone_lands():
    rig = Rig()
    rig.to_following()
    lost = CONFIG.lost_seconds + 0.1
    assert rig.step(lost).phase == Phase.REACQUIRING
    assert rig.step(aerial=[{"id": 4, "bbox": box(W / 2, 0.2)}]).phase == Phase.FOLLOWING
    assert rig.step(lost).phase == Phase.REACQUIRING
    status = rig.step(CONFIG.reacquire_seconds)
    assert status.phase == Phase.WAITING and status.message == messages.LOST
    assert rig.commands()[-1] == "land"
    assert rig.ground.config.selected_target_ids == []      # wall-camera lock released
    assert rig.step(CONFIG.retrigger_cooldown_seconds, ground=[{"id": 3, "bbox": [0, 0, 5, 9]}]).phase == Phase.WAITING


def test_low_battery_lands():
    rig = Rig()
    person = rig.to_following()
    rig.telemetry["battery_percent"] = CONFIG.land_battery_percent
    assert rig.step(aerial=[person]).message == messages.BATTERY_LOW
    assert rig.commands()[-1] == "land"


def test_search_gives_up_and_lands():
    rig = Rig()
    rig.service.set_mode("auto")
    rig.step()
    rig.step(ground=[{"id": 3, "bbox": [0, 0, 50, 100]}])
    rig.reid.matches_for.return_value = (True, [])
    rig.step()
    rig.telemetry["height_cm"] = CONFIG.search_height_cm
    rig.step(aerial=[])
    rig.step(aerial=[])
    rig.controller.tick()
    assert rig.sent().yaw == CONFIG.search_yaw_power        # turning to look around
    assert rig.step(CONFIG.search_timeout_seconds, aerial=[]).message == messages.NOT_FOUND


def test_switching_to_manual_mid_flight_hovers_and_hands_over():
    rig = Rig()
    person = rig.to_following()
    rig.service.set_mode("manual")
    status = rig.step(aerial=[person])
    assert status.phase == Phase.OFF and messages.HANDOVER in status.message
    assert "land" not in rig.commands()
    operator = uuid4()
    assert rig.controller.connect(operator).flight_state == "airborne"   # the operator takes over at once
    assert rig.controller.is_owner(operator)
    rig.ground.frame_streamer.release.assert_called()


def test_unexpected_failure_while_flying_lands_and_returns_to_manual():
    rig = Rig()
    rig.to_following()
    rig.reid.matches_for.side_effect = RuntimeError("boom")
    rig.service.state.set_phase(Phase.REACQUIRING, rig.now[0])
    status = rig.step(aerial=[])
    assert status.mode == "manual" and "boom" in status.message
    assert rig.commands()[-1] == "land"


def test_blocked_until_every_check_passes():
    rig = Rig()
    rig.reid.available = False
    rig.service.set_mode("auto")
    rig.step()  # connects the drone and starts its camera
    status = rig.step(ground=[{"id": 3, "bbox": [0, 0, 5, 9]}])
    checks = {check.key: check.ok for check in status.checks}
    assert status.phase == Phase.BLOCKED and checks[Check.MATCHING] is False
    assert checks[Check.DRONE] and checks[Check.WALL_CAMERA]
    assert rig.ground.config.selected_target_ids == []


def test_emergency_needs_auto_control_and_stops_auto():
    rig = Rig()
    with pytest.raises(HTTPException):
        rig.service.emergency()
    rig.to_following()
    status = rig.service.emergency()
    assert status.mode == "manual" and status.message == messages.EMERGENCY
    rig.transport.emergency.assert_called_once()
    assert rig.step().phase == Phase.OFF


def test_auto_takes_over_a_browser_session_but_browsers_cannot_take_it_back():
    rig = Rig()
    browser = uuid4()
    rig.controller.connect(browser)
    rig.service.set_mode("auto")
    rig.step()
    assert rig.controller.is_owner(rig.service.link.session_id)
    with pytest.raises(HTTPException):
        rig.controller.connect(browser)


def test_simulated_frames_never_count_as_a_live_camera():
    rig = Rig()
    rig.service.set_mode("auto")
    frame = np.zeros((H, W, 3), dtype=np.uint8)
    rig.service.observe("ground", frame, [{"id": 1, "bbox": [0, 0, 5, 9]}], "synthetic")
    rig.service.tick()
    assert {c.key: c.ok for c in rig.service.status().checks}[Check.WALL_CAMERA] is False


def test_switch_to_manual_returns_only_after_the_drone_is_released():
    """The mission thread really runs here: Manual must hand over before the request returns."""
    rig = Rig(background=True, tick_seconds=0.01)
    try:
        rig.service.set_mode("auto")
        deadline = time.monotonic() + 5
        while not rig.controller.is_owner(rig.service.link.session_id):
            assert time.monotonic() < deadline, "auto never took control"
            rig.frames()
        assert rig.service.set_mode("manual").phase == Phase.OFF
        assert not rig.controller.is_owner(rig.service.link.session_id)
        rig.controller.connect(uuid4())  # an operator connecting right away is accepted
    finally:
        rig.service.close()


def test_switching_back_to_manual_before_the_first_step_never_takes_control():
    """Race fix: a mission step must not connect or take off after the operator chose Manual."""
    rig = Rig()
    rig.service.set_mode("auto")
    rig.service.set_mode("manual")
    rig.step()
    rig.transport.connect.assert_not_called()
    assert rig.service.status().phase == Phase.OFF


def test_manual_right_after_auto_never_waits_for_the_handover_timeout():
    """Auto then Manual before the mission engaged: nothing is held, so Manual returns at once."""
    rig = Rig()
    rig.service.set_mode("auto")
    rig.service._mode = "manual"  # The operator's Manual landed before the thread's first step.
    rig.step()
    assert rig.service._released.is_set()


def test_operator_switch_mid_step_blocks_take_off():
    rig = Rig()
    rig.service.set_mode("auto")
    rig.step()
    rig.step(ground=[{"id": 3, "bbox": [0, 0, 50, 100]}])
    rig.reid.matches_for.return_value = (True, [])
    real_status = rig.controller.status
    def switch_then_status():  # The operator presses Manual while this step is running.
        rig.service._set_mode_quietly("manual")
        return real_status()
    rig.controller.status = switch_then_status
    rig.step()
    assert "takeoff" not in rig.commands()


def test_refused_take_off_retries_the_same_person_after_the_cool_down():
    rig = Rig()
    rig.service.set_mode("auto")
    rig.step()
    person = [{"id": 3, "bbox": [0, 0, 50, 100]}]
    rig.step(ground=person)
    rig.reid.matches_for.return_value = (True, [])
    rig.controller._preflight_check = Mock(side_effect=HTTPException(409, "Battery 19% is below the minimum."))
    status = rig.step(ground=person)
    assert status.phase == Phase.WAITING and "Battery" in status.message
    assert rig.step(CONFIG.retrigger_cooldown_seconds, ground=person).phase == Phase.FINGERPRINT


def _log_events(rig):
    import json
    from pathlib import Path
    return [json.loads(line) for line in Path(rig.service.log.path).read_text().splitlines()]


def test_flight_log_records_the_whole_mission_for_review(tmp_path):
    rig = Rig(log_dir=str(tmp_path))
    rig.to_following()
    rig.step(CONFIG.lost_seconds + 0.1)
    rig.step(CONFIG.reacquire_seconds)          # gives up and lands
    rig.service.set_mode("manual")
    rig.step()
    events = _log_events(rig)
    names = [event["event"] for event in events]
    for expected in ("auto_on", "drone_connect", "drone_camera_start", "wall_target", "take_off",
                     "match_check", "locked", "land", "auto_off"):
        assert expected in names, expected
    phases = [event["phase"] for event in events if event["event"] == "phase"]
    assert phases[phases.index("searching"):].count("following") >= 1 and "landing" in phases
    landing = next(event for event in events if event["event"] == "phase" and event["phase"] == "landing")
    assert landing["message"] == messages.LOST
    assert all(isinstance(event["t"], (int, float)) for event in events)
    moves = [event for event in events if event["event"] == "move"]
    assert len(moves) < 20, "moves are logged only when they change, not every tick"
    assert rig.service.status().log_file == Path(rig.service.log.path).name


def test_a_broken_log_folder_never_stops_the_flight(tmp_path):
    blocked = tmp_path / "file-not-dir"
    blocked.write_text("x")
    rig = Rig(log_dir=str(blocked / "logs"))
    rig.to_following()                          # whole mission still works
    assert rig.service.status().log_file is None
