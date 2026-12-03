"""Turn one YOLO result's boxes into person records the rest of the pipeline understands."""
from typing import Dict, List, Tuple


def person_record(track_id, x1, y1, x2, y2, conf) -> Dict:
    cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
    return {
        "id": track_id,
        "bbox": [x1, y1, x2, y2],
        "conf": conf,
        "center": (cx, cy),
        "foot": (cx, y2),
        "width": x2 - x1,
        "height": y2 - y1,
        "is_intruder": False,
    }


def parse_boxes(results, use_tracking) -> Tuple[List[Dict], List[Dict]]:
    """(tracked persons, untracked detections).

    With tracking on, a box the tracker has not confirmed yet has no ID; it is reported
    separately so it can never borrow a stable suspect ID.
    """
    persons, untracked = [], []
    boxes = results[0].boxes if results else None
    if boxes is None:
        return persons, untracked
    for idx, box in enumerate(boxes):
        x1, y1, x2, y2 = map(int, box.xyxy[0].cpu().numpy())
        conf = float(box.conf[0].cpu().numpy())
        has_track_id = box.id is not None and len(box.id) > 0
        if use_tracking and not has_track_id:
            untracked.append({"id": None, "bbox": [x1, y1, x2, y2], "conf": conf, "is_intruder": False})
            continue
        track_id = int(box.id[0].cpu().numpy()) if has_track_id else idx + 1
        persons.append(person_record(track_id, x1, y1, x2, y2, conf))
    return persons, untracked
