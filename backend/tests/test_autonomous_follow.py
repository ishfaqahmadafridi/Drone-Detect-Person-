"""Autonomous movement arbitration, source identity and stop behavior; no aircraft contacted."""
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.core.config import FollowControlConfig, TelloControlConfig
from app.schemas.drone import DroneControlAxes, DroneControlInput, DroneFollowRequest, DroneTelemetry
from app.services.drone_control.controller import DroneMovementController
from app.services.drone_control.follow import FollowTargetStore


def build_follow(loss_grace):
    now = [100.0]
    store = FollowTargetStore(replace(FollowControlConfig(), loss_grace=loss_grace), clock=lambda: now[0])
    transport = Mock()
    transport.telemetry.return_value = None
    control = DroneMovementController(replace(TelloControlConfig(), mode="simulation"), transport,
                                      clock=lambda: now[0], follow_store=store)
    control._thread = Mock(is_alive=lambda: True)
    owner = uuid4()
    control.connect(owner)
    yield SimpleNamespace(control=control, store=store, transport=transport, owner=owner, now=now)
    control.close()


@pytest.fixture
def follow():
    """Strict: the first loss stops follow, so each loss rule is tested on its own."""
    yield from build_follow(loss_grace=0.0)


@pytest.fixture
def graceful():
    yield from build_follow(loss_grace=5.0)


def publish(f, bbox=(400, 300, 600, 500), source="synthetic", ids=(7,), identity="camera-1", confidence=.95):
    f.store.publish({"source_type": source, "frame_width": 1000, "frame_height": 1000,
                     "detections": [{"id": pid, "bbox": list(bbox), "conf": confidence} for pid in ids]},
                    f.now[0], identity)


def arm(f, sequence=1):
    f.control.action(f.owner, "takeoff")
    return f.control.set_follow(DroneFollowRequest(session_id=f.owner, sequence=sequence,
                              target_key=f.store.options(f.control.config.mode)[0].target_key))


def heartbeat(f, sequence=2, **axes):
    return f.control.input(DroneControlInput(session_id=f.owner, sequence=sequence,
                           follow_heartbeat=True, axes=DroneControlAxes(**axes)))


@pytest.mark.parametrize("bbox,axis,sign", [
    ((750, 300, 950, 500), "yaw", 1), ((50, 300, 250, 500), "yaw", -1),
    ((400, 300, 600, 500), "forward_back", 1), ((400, 100, 600, 800), "forward_back", -1),
])
def test_bounded_direction_and_no_altitude_without_a_height_reading(follow, bbox, axis, sign):
    f = follow
    publish(f, bbox)
    status = arm(f)
    assert status.control_mode == "autonomous"
    assert getattr(status.axes, axis) * sign > 0
    assert max(abs(v) for v in status.axes.model_dump().values()) <= f.store.config.max_speed
    assert status.axes.up_down == 0  # No fresh height reading, so altitude is never changed.
    if axis == "yaw":
        assert status.axes.left_right * sign > 0  # Slide toward the person as well as turning.
    else:
        assert status.axes.left_right == 0
    if axis == "yaw":
        assert status.axes.forward_back > 0  # Follow through the turn instead of pausing.


def test_centered_target_at_desired_size_hovers(follow):
    publish(follow, (400, 200, 600, 650))
    assert not any(arm(follow).axes.model_dump().values())


def test_manual_override_and_neutral_release_preserve_manual_controls(follow):
    f = follow
    publish(f)
    arm(f)
    assert heartbeat(f).control_mode == "autonomous"
    manual = f.control.input(DroneControlInput(session_id=f.owner, sequence=3, axes=DroneControlAxes(left_right=100)))
    assert manual.control_mode == "manual" and manual.axes.left_right == 100
    assert not any(f.control.input(DroneControlInput(session_id=f.owner, sequence=4)).axes.model_dump().values())
    assert heartbeat(f, 5).control_mode == "manual"  # Late follow heartbeat cannot re-arm.


@pytest.mark.parametrize("event", ["missing", "identity", "stale", "reset", "fallback", "low_confidence"])
def test_loss_latches_and_reused_id_does_not_reacquire(follow, event):
    f = follow
    publish(f)
    arm(f)
    if event == "missing":
        publish(f, ids=())
    elif event == "identity":
        publish(f, identity="camera-2")
    elif event == "stale":
        f.now[0] += f.store.config.target_timeout
    elif event == "reset":
        f.store.reset()
    elif event == "fallback":
        f.control.config = replace(f.control.config, mode="tello")
    else:
        publish(f, confidence=.1)
    status = heartbeat(f)
    assert status.control_mode == "manual" and status.follow.state == "stopped"
    assert not any(status.axes.model_dump().values())
    publish(f)
    assert heartbeat(f, 3).follow.state == "stopped"


def test_brief_disappearance_between_controller_ticks_invalidates_target(follow):
    f = follow
    publish(f)
    arm(f)
    publish(f, ids=())
    publish(f)
    assert heartbeat(f).follow.state == "stopped"


def test_operator_timeout_never_resumes_on_late_heartbeat(follow):
    f = follow
    publish(f)
    arm(f)
    f.now[0] += f.control.config.input_timeout
    publish(f)
    status = heartbeat(f)
    assert status.follow.state == "stopped"
    assert not any(status.axes.model_dump().values())


@pytest.mark.parametrize("action", ["hover", "land"])
def test_flight_actions_cancel_follow(follow, action):
    publish(follow)
    arm(follow)
    status = follow.control.action(follow.owner, action)
    assert status.control_mode == "manual"
    assert not any(status.axes.model_dump().values())


def test_emergency_and_send_failure_inhibit_follow(follow):
    f = follow
    publish(f)
    arm(f)
    f.transport.send_rc.side_effect = OSError("link lost")
    with pytest.raises(HTTPException):
        heartbeat(f)
    assert not f.control.connected
    assert f.control.follow.state == "stopped"


def test_emergency_requires_recovery_before_follow_can_be_armed_again(follow):
    f = follow
    publish(f)
    arm(f)
    assert f.control.emergency(f.owner).follow.state == "stopped"
    assert not any(f.control.axes.model_dump().values())
    with pytest.raises(HTTPException):
        heartbeat(f, 2, forward_back=20)
    f.control.connect(f.owner, confirmed_landed=True)
    assert arm(f, 3).follow.state == "following"


def test_owner_sequence_and_takeoff_required(follow):
    f = follow
    publish(f)
    key = f.store.options("simulation")[0].target_key
    for owner in (uuid4(), f.owner):
        with pytest.raises(HTTPException):
            f.control.set_follow(DroneFollowRequest(session_id=owner, sequence=1, target_key=key))
    assert f.control.flight_state == "landed"
    arm(f, 2)
    with pytest.raises(HTTPException):
        f.control.set_follow(DroneFollowRequest(session_id=f.owner, sequence=1))
    assert f.control.follow.state == "following"


@pytest.mark.parametrize("source", ["file", "synthetic", "rtsp", "webcam"])
def test_real_drone_rejects_non_tello_sources(follow, source):
    f = follow
    publish(f, source=source)
    key = f.store.options("simulation")[0].target_key if source in {"file", "synthetic"} else "not-available"
    f.control.config = replace(f.control.config, mode="tello")
    f.control.action(f.owner, "takeoff")
    with pytest.raises(HTTPException):
        f.control.set_follow(DroneFollowRequest(session_id=f.owner, sequence=1, target_key=key))
    assert not f.store.options("tello")


def test_low_battery_stops_follow(follow):
    publish(follow)
    arm(follow)
    follow.transport.telemetry.return_value = SimpleNamespace(fresh=True, battery_percent=10)
    follow.control.tick()
    assert follow.control.follow.state == "stopped"
    assert not any(follow.control.axes.model_dump().values())


def test_stale_inference_and_malformed_boxes_are_not_targets(follow):
    f = follow
    publish(f, (1, 1, float("nan"), 40))
    assert not f.store.options("simulation")
    payload = {"source_type": "tello", "frame_width": 1000, "frame_height": 1000,
               "detections": [{"id": 7, "bbox": [400, 300, 600, 500], "conf": .9}]}
    f.store.publish(payload, f.now[0] - 2, "camera")
    assert not f.store.options("tello")


def test_follow_api_and_reid_candidate_validation(follow, monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from app.api.v1.endpoints import drone_control
    from app.services.reid.service import reid_service
    f = follow
    publish(f)
    f.control.action(f.owner, "takeoff")
    monkeypatch.setattr(drone_control, "drone_movement_controller", f.control)
    candidate = SimpleNamespace(track_id=7, track_key="aerial-key", similarity=.8)
    reference = SimpleNamespace(target_key="ground-key", ground_track_id=2, candidates=[candidate])
    snapshot = Mock(return_value=SimpleNamespace(targets=[reference]))
    monkeypatch.setattr(reid_service, "snapshot", snapshot)
    app = FastAPI()
    app.include_router(drone_control.router, prefix="/api")
    client = TestClient(app)
    options = client.get("/api/drone/manual/follow/targets").json()
    assert len(options) == 2 and options[1]["ground_track_id"] == 2
    body = {"session_id": str(f.owner), "sequence": 1, **options[1]}
    assert client.post("/api/drone/manual/follow", json=body).json()["control_mode"] == "autonomous"
    snapshot.return_value = SimpleNamespace(targets=[])
    assert heartbeat(f).follow.state == "stopped"
    body["sequence"] = 3
    assert client.post("/api/drone/manual/follow", json=body).status_code == 409
    assert client.post("/api/drone/manual/follow", json={"session_id": str(f.owner), "sequence": 4}).json()["control_mode"] == "manual"


def test_weak_person_is_listed_but_cannot_start_follow(follow):
    f = follow
    publish(f, confidence=.4)  # above the list threshold, below the steering threshold
    option = f.store.options(f.control.config.mode)[0]
    assert option.followable is False
    f.control.action(f.owner, "takeoff")
    with pytest.raises(HTTPException) as refused:
        f.control.set_follow(DroneFollowRequest(session_id=f.owner, sequence=1, target_key=option.target_key))
    assert refused.value.status_code == 409


def test_locked_target_survives_a_dip_but_not_a_loss_of_confidence(follow):
    f = follow
    publish(f)
    arm(f)
    publish(f, confidence=.4)  # between the hold and steering thresholds: keep following
    assert heartbeat(f, 3).follow.state == "following"
    publish(f, confidence=.3)  # below the hold threshold: lost, latched
    assert heartbeat(f, 4).follow.state == "stopped"


def test_confidence_thresholds_must_be_ordered():
    with pytest.raises(ValueError):
        FollowControlConfig(list_min_confidence=.6)  # list threshold above the steering threshold
    with pytest.raises(ValueError):
        FollowControlConfig(hold_min_confidence=.6)  # hold threshold above the steering threshold



def test_availability_explains_why_nobody_can_be_followed(follow):
    f = follow
    assert f.store.availability("tello").reason == "no_fresh_frames"
    publish(f, source="file")
    assert f.store.availability("tello").reason == "source_not_live"  # recorded video never steers a real drone
    assert f.store.availability("simulation").available
    publish(f, source="tello")
    assert f.store.availability("tello").available
    f.now[0] += 5
    assert f.store.availability("tello").reason == "no_fresh_frames"


def test_failing_target_check_stops_follow_without_dropping_the_drone(follow):
    publish(follow)
    broken = []

    def validate(_track_id):
        if broken:
            raise RuntimeError("reid unavailable")

    follow.control.action(follow.owner, "takeoff")
    key = follow.store.options(follow.control.config.mode)[0].target_key
    follow.control.set_follow(DroneFollowRequest(session_id=follow.owner, sequence=1, target_key=key), validate)
    assert follow.control.follow.state == "following"
    broken.append(True)
    follow.control.tick()
    assert follow.control.follow.state == "stopped"
    assert follow.control.connected and follow.control.flight_state == "airborne"


def test_ground_height_telemetry_stops_follow_but_flight_state_is_untouched(follow):
    publish(follow)
    arm(follow)
    follow.transport.telemetry.return_value = SimpleNamespace(fresh=True, battery_percent=80, height_cm=120)
    follow.control.tick()
    assert follow.control.follow.state == "following"
    follow.transport.telemetry.return_value = SimpleNamespace(fresh=True, battery_percent=80, height_cm=0)
    follow.control.tick()
    assert follow.control.follow.state == "stopped"
    assert "ground" in follow.control.follow.reason
    assert follow.control.flight_state == "airborne"
    assert not any(follow.control.axes.model_dump().values())


def test_stale_or_missing_height_never_stops_follow(follow):
    publish(follow)
    arm(follow)
    follow.transport.telemetry.return_value = SimpleNamespace(fresh=False, battery_percent=80, height_cm=0)
    follow.control.tick()
    follow.transport.telemetry.return_value = SimpleNamespace(fresh=True, battery_percent=80, height_cm=None)
    follow.control.tick()
    assert follow.control.follow.state == "following"


def test_reid_yields_the_gpu_only_while_follow_is_steering(follow):
    publish(follow)
    assert not follow.store.steering
    arm(follow)
    assert follow.store.steering
    heartbeat(follow, sequence=2, yaw=40)  # the operator moves: manual takes over
    assert not follow.store.steering
    key = follow.store.options(follow.control.config.mode)[0].target_key
    follow.control.set_follow(DroneFollowRequest(session_id=follow.owner, sequence=3, target_key=key))
    assert follow.store.steering
    follow.control.emergency(follow.owner)
    assert not follow.store.steering


def test_automatic_follow_stop_is_logged_with_its_reason(follow, caplog):
    publish(follow)
    arm(follow)
    follow.now[0] += 5  # detections are now too old to steer from
    with caplog.at_level("WARNING"):
        follow.control.tick()
    assert follow.control.follow.state == "stopped"
    assert any("Autonomous follow ended" in record.getMessage() for record in caplog.records)


def wait(f, seconds, first_sequence):
    """Let time pass in operator-heartbeat sized steps, so only the target (not the control lease) times out."""
    step, status = .3, None
    for index in range(int(seconds / step) + 2):
        f.now[0] += step
        status = heartbeat(f, first_sequence + index)
    return status


def test_lost_target_hovers_and_the_same_person_resumes_the_lock(graceful):
    f = graceful
    publish(f, (750, 300, 950, 500))
    arm(f)
    f.now[0] += .3
    publish(f, ids=())  # The person leaves view.
    status = heartbeat(f)
    assert status.control_mode == "autonomous" and status.follow.state == "following"
    assert not any(status.axes.model_dump().values())
    assert "Hovering" in status.follow.reason
    assert f.store.steering is False  # ReID may use the GPU while nothing is steered.
    f.now[0] += .3
    publish(f, (750, 300, 950, 500))  # Same tracker id returns.
    status = heartbeat(f, 3)
    assert status.follow.state == "following" and status.axes.yaw > 0
    assert "found again" in status.follow.reason and f.store.steering is True


def test_lock_is_released_after_the_grace_period(graceful):
    f = graceful
    publish(f)
    arm(f)
    publish(f, ids=())
    assert heartbeat(f).follow.state == "following"
    status = wait(f, f.store.config.loss_grace, 3)
    assert status.control_mode == "manual" and status.follow.state == "stopped"
    publish(f)  # Even the same id cannot silently re-lock once released.
    assert heartbeat(f, 100).follow.state == "stopped"


@pytest.mark.parametrize("event", ["identity", "reset"])
def test_grace_never_resumes_on_a_new_source_or_tracker_restart(graceful, event):
    f = graceful
    publish(f)
    arm(f)
    f.now[0] += .3
    if event == "identity":
        publish(f, identity="camera-2")
    else:
        f.store.reset()
        publish(f)
    status = heartbeat(f)
    assert status.follow.state == "following" and not any(status.axes.model_dump().values())
    assert wait(f, f.store.config.loss_grace, 3).follow.state == "stopped"


def test_failing_target_check_is_logged_once_while_hovering(graceful, caplog):
    f = graceful
    publish(f)
    arm(f)
    f.control.follow_validator = Mock(side_effect=RuntimeError("reid unavailable"))
    for _ in range(5):
        f.control.tick()
    assert [r.getMessage() for r in caplog.records].count("Follow target check failed: reid unavailable") == 1
    assert f.control.follow.state == "following"


@pytest.mark.parametrize("fresh_frames,expected", [(True, "Target lost"), (False, "too slow or stale")])
def test_hover_reason_tells_slow_video_from_a_lost_person(graceful, fresh_frames, expected):
    f = graceful
    publish(f)
    arm(f)
    if fresh_frames:
        publish(f, ids=())  # A fresh frame, with the person gone.
        status = heartbeat(f)
    else:
        status = wait(f, f.store.config.target_timeout + .3, 2)  # No new frame at all.
    assert status.follow.state == "following" and expected in status.follow.reason


@pytest.mark.parametrize("height,expected_sign", [(150, 1), (250, 0)])
def test_person_above_centre_climbs_only_inside_the_height_band(follow, height, expected_sign):
    f = follow
    f.transport.telemetry.return_value = DroneTelemetry(fresh=True, age_s=0, height_cm=height, battery_percent=90)
    publish(f, (400, 100, 600, 450))  # Person high in the frame, otherwise centred and at the right size.
    status = arm(f)
    assert (status.axes.up_down > 0) == bool(expected_sign) and status.axes.up_down >= 0
