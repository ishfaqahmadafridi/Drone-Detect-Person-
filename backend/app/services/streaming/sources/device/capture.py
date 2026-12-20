"""Open and release capture handles, including scoped RTSP transport options."""
import os
from threading import RLock

try:
    import cv2
except ImportError:
    cv2 = None

from app.core.config import DEVICE_CAPTURE_BUFFER_SIZE, DEVICE_RTSP_TIMEOUT_US, TELLO_VIDEO_FFMPEG_OPTIONS, TELLO_VIDEO_TIMEOUT_MS
from app.utils.stream_url import is_network_url, is_rtsp_url, is_udp_url

_open_lock = RLock()
_OPTIONS_KEY = "OPENCV_FFMPEG_CAPTURE_OPTIONS"


def is_rtsp_source(source_path):
    return is_rtsp_url(source_path)


def is_video_file(source_path):
    return isinstance(source_path, str) and not source_path.isdigit() and not is_network_url(source_path)


def release_capture(capture):
    if capture is not None:
        try:
            capture.release()
        except Exception:
            pass


def open_capture(source_path, transport):
    if cv2 is None:
        return None
    cap_arg = int(source_path) if isinstance(source_path, str) and source_path.isdigit() else source_path
    capture = None
    # OpenCV reads process-wide FFmpeg options when constructing a capture.
    with _open_lock:
        network = is_rtsp_source(source_path)
        scoped_options = False
        previous = os.environ.get(_OPTIONS_KEY)
        try:
            if network:
                os.environ[_OPTIONS_KEY] = f"rtsp_transport;{transport}|timeout;{DEVICE_RTSP_TIMEOUT_US}"
                capture = cv2.VideoCapture(cap_arg, cv2.CAP_FFMPEG)
            elif is_udp_url(source_path):
                scoped_options = bool(TELLO_VIDEO_FFMPEG_OPTIONS)
                if scoped_options:
                    os.environ[_OPTIONS_KEY] = TELLO_VIDEO_FFMPEG_OPTIONS
                capture = cv2.VideoCapture(cap_arg, cv2.CAP_FFMPEG, [
                    cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, TELLO_VIDEO_TIMEOUT_MS,
                    cv2.CAP_PROP_READ_TIMEOUT_MSEC, TELLO_VIDEO_TIMEOUT_MS,
                ])
            else:
                capture = cv2.VideoCapture(cap_arg)
            if not capture.isOpened():
                release_capture(capture)
                return None
            if network:
                capture.set(cv2.CAP_PROP_BUFFERSIZE, DEVICE_CAPTURE_BUFFER_SIZE)
            return capture
        except Exception:
            release_capture(capture)
            return None
        finally:
            if network or scoped_options:
                if previous is None:
                    os.environ.pop(_OPTIONS_KEY, None)
                else:
                    os.environ[_OPTIONS_KEY] = previous
