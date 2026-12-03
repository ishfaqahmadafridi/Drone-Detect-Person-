"""
Process-wide unique track IDs for Ultralytics trackers.

The ground and aerial pipelines run in one process. Ultralytics hands out IDs in one of two
ways, depending on the version:

* Older 8.4 releases: ONE class-level counter (`BaseTrack._count`) shared by every tracker,
  rewound to zero whenever any tracker is created or reset.
* Newer 8.4 releases: a counter PER tracker (`tracker._ids`), restarted at 1 when that
  tracker is created or reset.

Either way, the two channels end up issuing the same numbers (and a reset in one channel
re-issues IDs still alive in the other): two people share an ID and a selected suspect can
jump to someone else.

`install_unique_track_ids()` routes both mechanisms to one monotonic counter for the life of
the process, allocated under a lock so concurrent channels never receive the same number.
Track *state* is still cleared by `tracker.reset()`; only the ID rewind is removed. Idempotent.
"""

import importlib
import inspect
import itertools
import threading

_lock = threading.Lock()
_installed = False

# Modules whose tracker classes may keep their own ID counter (newer Ultralytics releases).
_TRACKER_MODULES = (
    "ultralytics.trackers.byte_tracker",
    "ultralytics.trackers.bot_sort",
    "ultralytics.trackers.oc_sort",
    "ultralytics.trackers.deep_oc_sort",
    "ultralytics.trackers.fast_tracker",
    "ultralytics.trackers.track_tracker",
)


class _ProcessIds:
    """An endless iterator over the shared counter: what per-tracker code calls `next()` on."""

    def __init__(self, next_id):
        self._next_id = next_id

    def __iter__(self):
        return self

    def __next__(self) -> int:
        return self._next_id()


def _tracker_classes():
    """Tracker classes (not track classes) that define their own `reset_id`."""
    for name in _TRACKER_MODULES:
        try:
            module = importlib.import_module(name)
        except ImportError:
            continue  # Not every release ships every tracker.
        for cls in vars(module).values():
            if (inspect.isclass(cls) and cls.__module__ == name and "reset_id" in vars(cls)
                    and callable(getattr(cls, "update", None)) and callable(getattr(cls, "reset", None))):
                yield cls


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

        # Older releases: every track asks the shared class-level counter.
        BaseTrack.next_id = staticmethod(next_id)
        BaseTrack.reset_id = staticmethod(reset_id)

        # Newer releases: each tracker builds its own counter in `reset_id()` (called on create
        # and on reset) and gives it to new tracks. Hand every tracker the shared counter instead.
        shared = _ProcessIds(next_id)

        def tracker_reset_id(self) -> None:
            self._ids = shared

        for cls in _tracker_classes():
            cls.reset_id = tracker_reset_id
        _installed = True
