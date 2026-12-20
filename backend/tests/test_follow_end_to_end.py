"""Autonomous follow end to end: HTTP API -> controller -> real UDP -> loopback Tello peer.

A feeder thread plays the part of the vision pipeline, publishing detections the way a live
drone camera would; the assertions read the rc packets the aircraft would have received.
"""
import threading
import time
from dataclasses import replace
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.config import FollowControlConfig, TelloControlConfig
from app.services.drone_control.controller import DroneMovementController
from app.services.drone_control.follow import FollowTargetStore
from tests.support.tello_emulator import TelloEmulator
from tests.support.udp_helpers import send_state, wait_for

FRAME = 1000
PERSON_RIGHT_AND_HIGH = (700, 100, 900, 550)   # Right of centre, above centre, about the right size.
PERSON_CENTRED = (400, 275, 600, 725)           # Centred and at the desired size: nothing to correct.


class Camera:
    """Publishes one detection per frame interval, like a live video feed; can be paused to lose the person."""

    def __init__(self, store, interval=0.04):
        self.store, self.interval = store, interval
        self.bbox, self.visible, self.person_id = PERSON_RIGHT_AND_HIGH, True, 5
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _run(self):
        while not self.stop.wait(self.interval):
            detections = [{"id": self.person_id, "bbox": list(self.bbox), "conf": .95}] if self.visible else []
            self.store.publish({"source_type": "tello", "frame_width": FRAME, "frame_height": FRAME,
                                "detections": detections}, time.monotonic(), "tello-session")

    def close(self):
        self.stop.set()
        self.thread.join(timeout=1)


@pytest.fixture
def flight(monkeypatch):
    from app.api.v1.endpoints import drone_control
    peer = TelloEmulator()
    follow_config = replace(FollowControlConfig(), loss_grace=0.8, target_timeout=0.5, acceleration=10000)
    store = FollowTargetStore(follow_config)
    controller = DroneMovementController(replace(TelloControlConfig(), mode="tello",
        host="127.0.0.1", port=peer.port, local_port=0, state_port=0,
        command_timeout=0.15, flight_command_timeout=0.6, connect_attempts=1,
        command_gap=0.0, send_interval=0.02, input_timeout=0.5), follow_store=store)
    monkeypatch.setattr(drone_control, "drone_movement_controller", controller)
    app = FastAPI()
    app.include_router(drone_control.router, prefix="/api")
    camera = Camera(store)
    session = {"session_id": str(uuid4())}
    with TestClient(app) as client:
        client.controller, client.session, client.sequence = controller, session, 0
        yield client, peer, camera
    camera.close()
    controller.close()
    peer.close()


def api(client, path, body=None, method="post"):
    client.sequence += 1
    payload = {**client.session, "sequence": client.sequence, **(body or {})}
    url = "/api/drone/manual/" + path
    return client.get(url) if method == "get" else client.post(url, json=payload)


def last_rc(peer):
    """The newest rc packet as (left_right, forward_back, up_down, yaw), or None."""
    packets = [p for p in peer.snapshot() if p.startswith("rc ")]
    return tuple(int(v) for v in packets[-1].split()[1:]) if packets else None


def heartbeat(client):
    """The browser keeps an autonomous flight alive with follow heartbeats."""
    return api(client, "input", {"follow_heartbeat": True, "axes": {}}).json()


def start_follow(client, camera):
    assert api(client, "connect").status_code == 200
    assert api(client, "action", {"action": "takeoff"}).json()["flight_state"] == "airborne"
    send_state(client.controller, "pitch:0;roll:0;yaw:0;h:150;bat:80;tof:100;temph:40;time:0;\r\n")
    wait_for(lambda: client.controller.status().telemetry and client.controller.status().telemetry.fresh)
    wait_for(lambda: api(client, "follow/targets", method="get").json())
    target = api(client, "follow/targets", method="get").json()[0]
    reply = api(client, "follow", {"target_key": target["target_key"]})
    assert reply.status_code == 200 and reply.json()["control_mode"] == "autonomous"
    return target


def test_person_on_the_right_and_high_makes_the_drone_turn_slide_right_and_climb(flight):
    client, peer, camera = flight
    start_follow(client, camera)
    wait_for(lambda: (rc := last_rc(peer)) and rc[3] > 0 and rc[0] > 0 and rc[2] > 0)
    left_right, forward_back, up_down, yaw = last_rc(peer)
    assert max(abs(left_right), abs(forward_back), abs(up_down), abs(yaw)) <= client.controller.follow_store.config.max_speed


def test_person_on_the_left_and_low_makes_the_drone_turn_slide_left_and_descend(flight):
    client, peer, camera = flight
    camera.bbox = (100, 450, 300, 900)
    start_follow(client, camera)
    wait_for(lambda: (rc := last_rc(peer)) and rc[3] < 0 and rc[0] < 0 and rc[2] < 0)


def test_centred_person_at_the_right_size_leaves_the_drone_hovering(flight):
    client, peer, camera = flight
    camera.bbox = PERSON_CENTRED
    start_follow(client, camera)
    time.sleep(.3)
    assert last_rc(peer) == (0, 0, 0, 0)


def test_the_ceiling_stops_climbing_but_keeps_turning(flight):
    client, peer, camera = flight
    start_follow(client, camera)
    send_state(client.controller, "pitch:0;roll:0;yaw:0;h:260;bat:80;tof:100;temph:40;time:0;\r\n")
    wait_for(lambda: (rc := last_rc(peer)) and rc[3] > 0 and rc[2] == 0)


def test_lost_person_hovers_keeps_the_lock_and_resumes_when_they_return(flight):
    client, peer, camera = flight
    start_follow(client, camera)
    wait_for(lambda: (rc := last_rc(peer)) and rc[3] > 0)
    camera.visible = False
    wait_for(lambda: last_rc(peer) == (0, 0, 0, 0))
    status = heartbeat(client)
    assert status["control_mode"] == "autonomous" and "Hovering" in status["follow"]["reason"]
    camera.visible = True
    wait_for(lambda: (rc := last_rc(peer)) and rc[3] > 0)
    assert "found again" in heartbeat(client)["follow"]["reason"]


def test_lock_is_released_after_the_grace_period_and_stays_released(flight):
    client, peer, camera = flight
    start_follow(client, camera)
    camera.visible = False
    deadline = time.monotonic() + 3
    status = heartbeat(client)
    while status["control_mode"] == "autonomous" and time.monotonic() < deadline:
        time.sleep(.1)
        status = heartbeat(client)
    assert status["control_mode"] == "manual" and status["follow"]["state"] == "stopped"
    camera.visible = True  # The same person returning must not silently re-lock.
    time.sleep(.3)
    assert heartbeat(client)["follow"]["state"] == "stopped"
    assert last_rc(peer) == (0, 0, 0, 0)


def test_manual_input_takes_over_from_follow_immediately(flight):
    client, peer, camera = flight
    start_follow(client, camera)
    wait_for(lambda: (rc := last_rc(peer)) and rc[3] > 0)
    result = api(client, "input", {"axes": {"left_right": -30}}).json()
    assert result["control_mode"] == "manual"
    wait_for(lambda: last_rc(peer) == (-30, 0, 0, 0))


def test_land_cancels_follow_and_the_aircraft_receives_land(flight):
    client, peer, camera = flight
    start_follow(client, camera)
    assert api(client, "action", {"action": "land"}).json()["flight_state"] == "landed"
    assert "land" in peer.snapshot()
    assert client.controller.status().control_mode == "manual"
