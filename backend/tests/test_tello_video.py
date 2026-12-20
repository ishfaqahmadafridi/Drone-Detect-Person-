"""Camera orchestration uses mocked capture and control; no aircraft traffic."""
import os
import time
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from app.core.config import TELLO_VIDEO_URL, TELLO_VIDEO_TIMEOUT_MS
from app.services.drone_control.video import start_video, video_status
from app.services.streaming.sources.device import capture


def test_camera_request_switches_existing_pipeline_and_waits_for_real_frames():
    controller = Mock()
    stream = SimpleNamespace(source_type="tello", source_provider=SimpleNamespace(last_frame_at=None), set_source=Mock())
    result = start_video(controller, "session", stream)
    controller.start_video.assert_called_once_with("session")
    stream.set_source.assert_called_once_with("tello", TELLO_VIDEO_URL, transport="udp")
    assert result.requested and not result.receiving
    stream.source_provider.last_frame_at = time.monotonic()
    assert video_status(stream).receiving
    stream.source_provider.last_frame_at = 0
    assert not video_status(stream).receiving
    stream.source_type = "synthetic"
    assert not video_status(stream).requested


def test_udp_capture_has_bounded_open_and_read_and_is_not_a_file():
    assert not capture.is_video_file(TELLO_VIDEO_URL)
    handle = Mock()
    with patch.object(capture.cv2, "VideoCapture", return_value=handle) as opened:
        assert capture.open_capture(TELLO_VIDEO_URL, "udp") is handle
    opened.assert_called_once_with(TELLO_VIDEO_URL, capture.cv2.CAP_FFMPEG, [
        capture.cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, TELLO_VIDEO_TIMEOUT_MS,
        capture.cv2.CAP_PROP_READ_TIMEOUT_MSEC, TELLO_VIDEO_TIMEOUT_MS,
    ])


def test_video_url_asks_for_a_large_udp_receive_buffer():
    from app.core.config import TELLO_VIDEO_SOCKET_BUFFER_BYTES
    assert TELLO_VIDEO_SOCKET_BUFFER_BYTES >= 1024 * 1024
    assert f"buffer_size={TELLO_VIDEO_SOCKET_BUFFER_BYTES}" in TELLO_VIDEO_URL
    assert "overrun_nonfatal=1" in TELLO_VIDEO_URL and "timeout=" in TELLO_VIDEO_URL


@pytest.mark.parametrize("original", [None, "custom;existing"])
def test_udp_capture_uses_low_latency_flags_only_while_opening(original, monkeypatch):
    key = "OPENCV_FFMPEG_CAPTURE_OPTIONS"
    monkeypatch.delenv(key, raising=False) if original is None else monkeypatch.setenv(key, original)
    seen = {}

    def open_stream(*args):
        seen["options"] = os.environ.get(key)
        return Mock()

    with patch.object(capture.cv2, "VideoCapture", side_effect=open_stream):
        capture.open_capture(TELLO_VIDEO_URL, "udp")
    assert "fflags;nobuffer" in seen["options"] and "flags;low_delay" in seen["options"]
    assert os.environ.get(key) == original  # Other captures (RTSP, files) are unaffected.


def test_udp_capture_flags_can_be_disabled(monkeypatch):
    monkeypatch.setattr(capture, "TELLO_VIDEO_FFMPEG_OPTIONS", "")
    monkeypatch.setenv("OPENCV_FFMPEG_CAPTURE_OPTIONS", "original")
    seen = []

    def open_stream(*args):
        seen.append(os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"])
        return Mock()

    with patch.object(capture.cv2, "VideoCapture", side_effect=open_stream):
        capture.open_capture(TELLO_VIDEO_URL, "udp")
    assert seen == ["original"]
