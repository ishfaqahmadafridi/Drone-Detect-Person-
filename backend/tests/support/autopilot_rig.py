"""Shared fixtures for the Auto mode tests: a fake drone, fake cameras and a fake clock.

The rig drives the real DroneMovementController with a mock transport, so every command Auto
mode would send to the drone is observable and nothing flies.
"""
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np

from app.core.config import AutopilotConfig, TelloControlConfig
from app.schemas.drone import DroneTelemetry
from app.schemas.autopilot import AutopilotPhase as Phase
from app.services.autopilot.service import AutopilotService
from app.services.drone_control.controller import DroneMovementController
from app.services.reid.matching import RankedMatch


CONFIG = AutopilotConfig()
W, H = 960, 720


def match(key, track_id, similarity, frame_idx=1):
    return RankedMatch(track_key=key, track_id=track_id, similarity=similarity, image="", frame_idx=frame_idx, seen_at=0.0)


def box(cx, height_fraction, width=60):
    h = height_fraction * H
    return [cx - width / 2, H / 2 - h / 2, cx + width / 2, H / 2 + h / 2]


class Rig:
    def __init__(self, background=False, **overrides):
        self.now = [0.0]
        self.telemetry = {"battery_percent": 80, "height_cm": 0}
        self.transport = Mock()
        self.transport.telemetry.side_effect = lambda: DroneTelemetry(age_s=0.1, fresh=True, **self.telemetry)
        self.controller = DroneMovementController(replace(TelloControlConfig(), mode="tello"), self.transport,
                                                  clock=lambda: self.now[0])
        self.controller._thread = Mock(is_alive=lambda: True)
        self.ground = SimpleNamespace(frame_streamer=Mock(), source_type="webcam",
                                      config=SimpleNamespace(selected_target_ids=[]))
        self.ground.set_tracking_mode = Mock(side_effect=self._select)
        self.aerial = SimpleNamespace(frame_streamer=Mock(), source_type="synthetic")
        self.reid = SimpleNamespace(available=True, matches_for=Mock(return_value=(False, [])))
        self.start_video = Mock(side_effect=lambda controller, owner, aerial: setattr(aerial, "source_type", "tello"))
        self.service = AutopilotService(replace(CONFIG, **overrides), controller=self.controller,
                                        sessions={"ground": self.ground, "aerial": self.aerial}.__getitem__,
                                        reid=self.reid, start_video=self.start_video,
                                        clock=lambda: self.now[0], background=background)

    def _select(self, mode, ids=None):
        self.ground.config.selected_target_ids = list(ids or []) if mode == "manual" else []

    def frames(self, ground=(), aerial=()):
        frame = np.zeros((H, W, 3), dtype=np.uint8)
        self.service.observe("ground", frame, list(ground), "webcam")
        self.service.observe("aerial", frame, list(aerial), self.aerial.source_type)  # live once started

    def step(self, seconds=0.1, **frames):
        self.now[0] += seconds
        self.frames(**frames)
        self.service.tick()
        return self.service.status()

    def sent(self):
        return self.transport.send_rc.call_args.args[0] if self.transport.send_rc.called else None

    def commands(self):
        return [call.args[0] for call in self.transport.command.call_args_list]

    def to_following(self):
        """Drive a full mission up to a confirmed lock on drone track 4."""
        service = self.service
        service.set_mode("auto")
        self.step()                                             # connects + starts the drone camera
        assert self.start_video.called and self.controller.is_owner(service.link.session_id)
        status = self.step(ground=[{"id": 3, "bbox": [0, 0, 50, 100]}])
        assert status.phase == Phase.FINGERPRINT and self.ground.config.selected_target_ids == [3]
        self.reid.matches_for.return_value = (True, [])
        assert self.step().phase == Phase.TAKING_OFF
        assert "takeoff" in self.commands()
        self.telemetry["height_cm"] = CONFIG.search_height_cm
        assert self.step().phase == Phase.SEARCHING
        self.controller.tick()
        person = {"id": 4, "bbox": box(W / 2, 0.2)}
        assert self.step(aerial=[person]).phase == Phase.VERIFYING
        for frame_idx in (1, 2):
            self.reid.matches_for.return_value = (True, [match("k4", 4, 0.8, frame_idx), match("k5", 5, 0.4, frame_idx)])
            status = self.step(aerial=[person])
        assert status.phase == Phase.FOLLOWING and status.locked_track_id == 4
        return person
