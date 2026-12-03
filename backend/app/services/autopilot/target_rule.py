"""Which wall-camera person the drone should go after."""
from typing import Iterable, Optional


def person_ids(detections: Iterable[dict]) -> set[int]:
    return {d.get("id") for d in detections if isinstance(d.get("id"), int) and d.get("id") >= 0}


def choose_ground_target(detections, operator_ids, excluded_ids) -> Optional[int]:
    """The operator's selected suspect wins; otherwise the person seen first.

    Track IDs are process-wide and increasing (see tracking/track_ids.py), so the
    lowest visible ID is the person who has been on camera the longest.
    """
    visible = person_ids(detections) - set(excluded_ids)
    for pid in operator_ids:
        if pid in visible:
            return pid
    return min(visible) if visible else None
