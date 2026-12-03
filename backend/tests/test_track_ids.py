"""
Track IDs must stay unique while the ground and aerial trackers start, reset and run
concurrently in one process (Ultralytics' default counter is shared and rewinds to zero).
"""

import threading
import unittest

import numpy as np

from app.services.tracking.track_ids import install_unique_track_ids


def _detections(*boxes):
    """Real Ultralytics tracker input built from (x1, y1, x2, y2) person boxes."""
    from ultralytics.engine.results import Boxes
    rows = np.array([[x1, y1, x2, y2, 0.9, 0] for x1, y1, x2, y2 in boxes], dtype=np.float32)
    return Boxes(rows, orig_shape=(720, 960)).numpy()


def _tracker():
    """ByteTrack configured exactly as the app's tracker file configures it."""
    from ultralytics.trackers.byte_tracker import BYTETracker
    from ultralytics.utils import YAML, IterableSimpleNamespace
    from ultralytics.utils.checks import check_yaml
    return BYTETracker(IterableSimpleNamespace(**YAML.load(check_yaml("bytetrack.yaml"))))


class TestUniqueTrackIds(unittest.TestCase):
    def setUp(self):
        install_unique_track_ids()

    def _ids(self, tracker, *boxes):
        out = np.zeros((0, 0))
        for _ in range(3):  # Tracks are confirmed after consecutive frames.
            out = tracker.update(_detections(*boxes))
        return {int(row[4]) for row in out}

    def test_other_channel_starting_or_resetting_never_reissues_live_ids(self):
        aerial = _tracker()
        live = self._ids(aerial, (100, 100, 120, 140), (300, 300, 320, 340))
        self.assertEqual(len(live), 2)

        ground = _tracker()  # Creating a tracker used to rewind the shared counter.
        ground_ids = self._ids(ground, (50, 50, 70, 90))
        ground.reset()  # So did a reset (source switch, video loop, view change).

        newcomers = self._ids(aerial, (100, 100, 120, 140), (300, 300, 320, 340), (500, 200, 520, 240)) - live
        self.assertEqual(len(newcomers), 1)
        self.assertFalse(newcomers & live, "a new person received an ID that is still in use")
        self.assertFalse(ground_ids & live)

    def test_concurrent_allocation_is_unique(self):
        from ultralytics.trackers.basetrack import BaseTrack

        issued, guard = [], threading.Lock()

        def allocate():
            ids = [BaseTrack.next_id() for _ in range(500)]
            with guard:
                issued.extend(ids)

        workers = [threading.Thread(target=allocate) for _ in range(4)]
        for worker in workers:
            worker.start()
        for worker in workers:
            worker.join()
        self.assertEqual(len(issued), len(set(issued)))

    def test_install_is_idempotent(self):
        from ultralytics.trackers.basetrack import BaseTrack

        first = BaseTrack.next_id()
        install_unique_track_ids()
        BaseTrack.reset_id()
        self.assertGreater(BaseTrack.next_id(), first)


if __name__ == "__main__":
    unittest.main()
