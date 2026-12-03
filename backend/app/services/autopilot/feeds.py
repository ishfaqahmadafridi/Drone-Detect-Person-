"""Latest real detections per camera, and keeping those cameras' detection loops running.

Frame threads write through `FeedBoard.put` while holding their channel's frame lock, so the
board uses its own short lock and never calls out.
"""
import threading
from dataclasses import dataclass
from typing import Optional

from app.core.constants import SOURCE_TYPE_SYNTHETIC
from app.services.autopilot.target_rule import person_ids


@dataclass(frozen=True)
class Feed:
    detections: tuple
    width: int
    height: int
    at: float  # Monotonic time the frame was processed.

    @property
    def ids(self) -> set[int]:
        return person_ids(self.detections)

    def find(self, track_id) -> Optional[dict]:
        if track_id is None:
            return None
        return next((d for d in self.detections if d.get("id") == track_id and d.get("bbox")), None)


class FeedBoard:
    def __init__(self, clock):
        self._clock = clock
        self._lock = threading.Lock()
        self._feeds = {}

    def put(self, channel, frame, detections, source_type) -> None:
        """Simulated frames never count: a camera is live only while real frames arrive."""
        if frame is None or source_type == SOURCE_TYPE_SYNTHETIC:
            return
        height, width = frame.shape[:2]
        feed = Feed(tuple({"id": d.get("id"), "bbox": d.get("bbox")} for d in detections),
                    int(width), int(height), self._clock())
        with self._lock:
            self._feeds[channel] = feed

    def latest(self, channel, now, max_age) -> Optional[Feed]:
        with self._lock:
            feed = self._feeds.get(channel)
        return feed if feed is not None and now - feed.at <= max_age else None

    def clear(self) -> None:
        with self._lock:
            self._feeds.clear()


class StreamHolds:
    """Counts the mission as a viewer of each channel, so detection runs with no browser open.

    Follows session swaps (camera wall promotion) by releasing the old streamer first.
    """

    def __init__(self, sessions):
        self._sessions = sessions
        self._held = {}

    def sync(self, channels) -> None:
        for channel in channels:
            streamer = self._sessions(channel).frame_streamer
            held = self._held.get(channel)
            if held is not streamer:
                if held is not None:
                    held.release()
                streamer.acquire()
                self._held[channel] = streamer

    def release_all(self) -> None:
        for streamer in self._held.values():
            streamer.release()
        self._held.clear()
