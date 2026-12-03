"""Turn one frame's detections into short per-person crop sequences (tracklets). Cheap, sampled work."""
import time
from collections import deque

from app.services.reid.crops import person_crop, thumbnail
from app.services.reid.tracklets import Tracklet


def sample_tracks(tracks, frame, detections, frame_idx, priority_ids, protected_ids, settings, now):
    """Add at most one crop per person per `sample_seconds` to `tracks` (mutated in place).

    Existing tracks and selected targets go first, so a crowded scene never crowds them out.
    When full, a newcomer replaces the longest-unseen track that is neither visible in this
    frame nor in `protected_ids`, instead of waiting for the full TTL.
    """
    visible_ids = {d.get("id") for d in detections}
    ordered = sorted(detections, key=lambda d: (d.get("id") not in priority_ids, d.get("id") not in tracks))
    for detection in ordered:
        pid = detection.get("id")
        if not isinstance(pid, int) or pid < 0:
            continue
        track = tracks.get(pid)
        if track is None:
            track = Tracklet(pid, deque(maxlen=settings.sequence_length))
        track.last_seen = now
        if now - track.last_sample < settings.sample_seconds:
            continue
        crop = person_crop(frame, detection, settings)
        if crop is None:
            continue
        if pid not in tracks and len(tracks) >= settings.max_tracks and not _evict_one(tracks, visible_ids, protected_ids):
            continue
        tracks[pid] = track
        track.frames.append(crop)
        track.last_sample, track.seen_at = now, time.time()
        track.frame_idx = frame_idx
        track.image = thumbnail(crop, settings.jpeg_quality)
        track.version += 1


def _evict_one(tracks, visible_ids, protected_ids):
    removable = [track for track in tracks.values()
                 if track.track_id not in visible_ids and track.track_id not in protected_ids]
    if not removable:
        return False
    del tracks[min(removable, key=lambda track: track.last_seen).track_id]
    return True


def expire_tracks(channels, now, ttl_seconds):
    for tracks in channels.values():
        for pid in [pid for pid, track in tracks.items() if now - track.last_seen > ttl_seconds]:
            del tracks[pid]


def copy_reference(ref, track, sequence_length):
    """Fill a selected person's reference from their ground track, once, and never from a reused ID."""
    if track is None or len(ref.frames) >= sequence_length:
        return
    if ref.origin_key and ref.origin_key != track.key:
        return  # Never borrow a reused tracker ID after a gap.
    ref.origin_key = track.key
    ref.frames = deque(track.frames, maxlen=sequence_length)
    ref.image, ref.frame_idx, ref.seen_at = track.image, track.frame_idx, track.seen_at
    ref.last_seen, ref.version = track.last_seen, track.version
