"""Runtime aerial model switch: hot-swap, validation, follow guard and detector reload."""
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.services.detector import DronePersonDetectorService
from app.services.inference import MultiViewInferenceService
from app.services.inference import dispatcher
from main import app

client = TestClient(app)


class FakeModel:
    names = {0: "person"}


@pytest.fixture
def service():
    svc = MultiViewInferenceService()
    with patch("app.services.inference.dispatcher.ModelWeightLoader.verify_and_load",
               side_effect=lambda view, profile, models_dir: FakeModel()) as loader:
        svc.loader = loader
        yield svc


def test_options_list_both_profiles(service):
    options = dispatcher.aerial_options()
    assert {item["id"] for item in options["options"]} == {"general", "visdrone"}
    assert options["active"] == service.aerial_profile


def test_switch_everywhere_updates_every_live_service_and_future_ones(service):
    other = MultiViewInferenceService()
    for svc in (service, other):
        svc.get_model("aerial")
    target = "visdrone" if service.aerial_profile == "general" else "general"
    original = service.aerial_profile
    try:
        assert dispatcher.set_aerial_profile_everywhere(target) is True
        assert service.aerial_profile == other.aerial_profile == target
        assert MultiViewInferenceService().aerial_profile == target
        assert dispatcher.set_aerial_profile_everywhere(target) is False
    finally:
        dispatcher.set_aerial_profile_everywhere(original)
        dispatcher._runtime["aerial"] = None
    assert service.aerial_profile == original


def test_everywhere_rolls_back_when_a_load_fails(service):
    other = MultiViewInferenceService()
    service.get_model("aerial"); other.get_model("aerial")
    target = "visdrone" if service.aerial_profile == "general" else "general"
    original = service.aerial_profile
    calls = {"n": 0}

    def flaky(view, profile, models_dir):
        calls["n"] += 1
        if calls["n"] == 2:
            raise OSError("disk")
        return FakeModel()
    service.loader.side_effect = flaky
    with pytest.raises(OSError):
        dispatcher.set_aerial_profile_everywhere(target)
    assert service.aerial_profile == other.aerial_profile == original
    assert dispatcher._runtime["aerial"] is None


def test_switch_swaps_profile_model_and_generation(service):
    target = "visdrone" if service.aerial_profile == "general" else "general"
    service.get_model("aerial")
    before = service.generation
    assert service.set_aerial_profile(target) is True
    assert service.aerial_profile == target and service.generation == before + 1
    expected = next(o["filename"] for o in dispatcher.aerial_options()["options"] if o["id"] == target)
    assert service.get_profile("aerial")["filename"] == expected
    assert service.set_aerial_profile(target) is False and service.generation == before + 1


def test_unknown_profile_is_rejected(service):
    with pytest.raises(ValueError):
        dispatcher.set_aerial_profile_everywhere("nonsense")


def test_failed_load_keeps_current_model(service):
    service.get_model("aerial")
    target = "visdrone" if service.aerial_profile == "general" else "general"
    before = service.aerial_profile
    service.loader.side_effect = FileNotFoundError("missing")
    with pytest.raises(FileNotFoundError):
        service.set_aerial_profile(target)
    assert service.aerial_profile == before and service.generation == 0


def test_running_detector_reloads_aerial_model_after_switch():
    svc = MultiViewInferenceService()
    with patch("app.services.inference.dispatcher.ModelWeightLoader.verify_and_load",
               side_effect=lambda view, profile, models_dir: FakeModel()):
        detector = DronePersonDetectorService(isolated=True)
        detector.inference = svc
        detector._generation = svc.generation
        detector.model = svc.get_model("aerial")
        detector.active_view = "aerial"
        old = detector.model
        svc.set_aerial_profile("visdrone" if svc.aerial_profile == "general" else "general")
        detector._reload_swapped_model()
    assert detector.model is not old and detector._generation == svc.generation


def test_endpoint_rejects_unknown_profile_and_active_follow():
    assert client.post("/api/stream/aerial-model", json={"profile": "nonsense"}).status_code == 400
    from app.services.drone_control.controller import drone_movement_controller
    with patch.object(drone_movement_controller.follow, "state", "following"):
        assert client.post("/api/stream/aerial-model", json={"profile": "general"}).status_code == 409
    assert client.get("/api/stream/aerial-model").status_code == 200
