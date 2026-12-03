"""
Process-wide unique track IDs for Ultralytics trackers.

Ultralytics keeps ONE class-level counter (`BaseTrack._count`) for every tracker in the
process and rewinds it to zero whenever any tracker is created or reset. The ground and
aerial pipelines run in one process, so a rewind in one channel (source switch, video loop,
perspective change, or the other channel starting) re-issues IDs that are still alive in the
other channel: two people share an ID and a selected suspect can jump to someone else.

`install_unique_track_ids()` makes IDs monotonic for the life of the process and allocates
them under a lock so concurrent channels never receive the same number. Track *state* is still
cleared by `tracker.reset()`; only the ID rewind is removed. Idempotent.
"""

import itertools
import threading

_lock = threading.Lock()
_installed = False


def install_unique_track_ids() -> None:
    global _installed
    with _lock:
        if _installed:
            return
        from ultralytics.trackers.basetrack import BaseTrack

        if not (callable(getattr(BaseTrack, "next_id", None)) and callable(getattr(BaseTrack, "reset_id", None))):
            raise RuntimeError("Unsupported Ultralytics tracker API: BaseTrack.next_id/reset_id not found")

        counter = itertools.count(BaseTrack._count + 1)
        allocate = threading.Lock()

        def next_id() -> int:
            with allocate:
                BaseTrack._count = next(counter)  # Mirrored for code that reads the attribute.
                return BaseTrack._count

        def reset_id() -> None:
            """Intentionally keeps the counter: IDs must stay unique across channels and resets."""

        BaseTrack.next_id = staticmethod(next_id)
        BaseTrack.reset_id = staticmethod(reset_id)
        _installed = True
