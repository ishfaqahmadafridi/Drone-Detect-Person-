"""FP16 is requested only for CUDA devices, and only when the setting allows it."""
import pytest

from app.core import config
from app.services.detector import precision


@pytest.mark.parametrize("device", ["cuda", "cuda:0", "CUDA:1"])
def test_cuda_uses_half_precision(device, monkeypatch):
    monkeypatch.setattr(config, "DETECTION_HALF_PRECISION", True)
    assert precision.precision_kwargs(device) in ({"quantize": "fp16"}, {"half": True})


@pytest.mark.parametrize("device", ["cpu", "mps", ""])
def test_other_devices_keep_the_library_default(device, monkeypatch):
    monkeypatch.setattr(config, "DETECTION_HALF_PRECISION", True)
    assert precision.precision_kwargs(device) == {}


def test_setting_can_turn_half_precision_off(monkeypatch):
    monkeypatch.setattr(config, "DETECTION_HALF_PRECISION", False)
    assert precision.precision_kwargs("cuda:0") == {}


def test_flag_matches_the_installed_library(monkeypatch):
    monkeypatch.setattr(config, "DETECTION_HALF_PRECISION", True)
    expected = {"quantize": "fp16"} if precision._USE_QUANTIZE else {"half": True}
    assert precision.precision_kwargs("cuda") == expected
