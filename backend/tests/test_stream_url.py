import pytest

from app.utils.stream_url import is_http_url, is_network_url, is_rtsp_url, is_udp_url
from app.utils.video_utils import validate_video_source
from app.services.streaming.sources.device.capture import is_video_file


@pytest.mark.parametrize("source,rtsp,http,udp", [
    ("rtsp://cam/live", True, False, False), ("RTSPS://cam/live", True, False, False),
    ("http://phone:8080/video", False, True, False), ("HTTPS://phone/video", False, True, False),
    ("udp://0.0.0.0:11111", False, False, True), ("video.mp4", False, False, False),
    ("0", False, False, False), (None, False, False, False), (7, False, False, False),
])
def test_classification_is_case_insensitive_and_type_safe(source, rtsp, http, udp):
    assert (is_rtsp_url(source), is_http_url(source), is_udp_url(source)) == (rtsp, http, udp)
    assert is_network_url(source) == (rtsp or http or udp)


def test_every_source_check_agrees_with_the_shared_rule():
    assert validate_video_source("RTSP://cam/live") == (True, "stream")
    assert validate_video_source("0") == (True, "webcam")
    assert is_video_file("clip.mp4") and not is_video_file("UDP://0.0.0.0:11111") and not is_video_file("2")


def test_response_schemas_describe_the_existing_payloads():
    from app.schemas.config import CameraSelectResponse, StatusMessageResponse, TrackingStatusResponse, ViewSwitchResponse
    assert TrackingStatusResponse(mode="auto", selected_ids=[3]).model_dump() == {"mode": "auto", "selected_ids": [3]}
    assert ViewSwitchResponse(message="ok", active_view="ground").active_view == "ground"
    assert CameraSelectResponse(active_view="ground", source_type=None, camera_id="CAM-1").camera_id == "CAM-1"
    assert StatusMessageResponse(status="ok", message="restarted").status == "ok"
