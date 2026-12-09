"""Autonomous movement arbitration, source identity and stop behavior; no aircraft contacted."""
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.core.config import FollowControlConfig, TelloControlConfig
from app.schemas.drone import DroneControlAxes, DroneControlInput, DroneFollowRequest
from app.services.drone_control.controller import DroneMovementController
from app.services.drone_control.follow import FollowTargetStore


@pytest.fixture
def follow():
    now = [100.0]
    store = FollowTargetStore(clock=lambda: now[0])
    transport = Mock()
    transport.telemetry.return_value = None
    control = DroneMovementController(replace(TelloControlConfig(), mode="simulation"), transport,
                                      clock=lambda: now[0], follow_store=store)
    control._thread = Mock(is_alive=lambda: True)
    owner = uuid4()
    control.connect(owner)
    yield SimpleNamespace(control=control, store=store, transport=transport, owner=owner, now=now)
    control.close()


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
def test_bounded_direction_and_no_altitude_or_strafe(follow, bbox, axis, sign):
    f = follow
    publish(f, bbox)
    status = arm(f)
    assert status.control_mode == "autonomous"
    assert getattr(status.axes, axis) * sign > 0
    assert max(abs(v) for v in status.axes.model_dump().values()) <= f.store.config.max_speed
    assert status.axes.left_right == status.axes.up_down == 0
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
