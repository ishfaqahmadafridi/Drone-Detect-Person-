"""Auto mode flight log: one JSON line per event, one file per Auto session.

Written for after-flight review: every phase change, readiness change, identity score, lock,
drone command and landing reason, with the time since the session started. Logging is
best-effort and never raises, so a full disk or a bad path can never affect the flight.
"""
import json
import logging
import os
import threading
import time
from datetime import datetime
from enum import Enum

from app.core.constants import AUTOPILOT_LOG_PREFIX, AUTOPILOT_LOG_SUBDIR
from app.core.paths import LOGS_DIR

logger = logging.getLogger(__name__)


def _plain(value):
    """JSON-safe copy: enums by value, pydantic models as dicts."""
    if isinstance(value, Enum):
        return value.value
    if hasattr(value, "model_dump"):
        return _plain(value.model_dump())
    if isinstance(value, dict):
        return {_plain(key): _plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_plain(item) for item in value]
    return value


class FlightLog:
    def __init__(self, enabled=True, directory="", clock=time.monotonic):
        self.enabled = enabled
        self.directory = directory or os.path.join(LOGS_DIR, AUTOPILOT_LOG_SUBDIR)
        self._clock = clock
        self._lock = threading.Lock()
        self._file = None
        self._path = None
        self._started = 0.0
        self._last = {}

    @property
    def path(self):
        with self._lock:
            return self._path

    def start(self) -> None:
        """Open a new file for this Auto session (closes any previous one)."""
        if not self.enabled:
            return
        with self._lock:
            self._close_locked()
            try:
                os.makedirs(self.directory, exist_ok=True)
                name = f"{AUTOPILOT_LOG_PREFIX}{datetime.now().strftime('%Y%m%d-%H%M%S')}.jsonl"
                self._path = os.path.join(self.directory, name)
                self._file = open(self._path, "a", encoding="utf-8", buffering=1)  # Line-buffered.
                self._started = self._clock()
                self._last.clear()
            except OSError:
                logger.exception("Could not open the Auto flight log; flying continues without it")
                self._file = None

    def record(self, event, **fields) -> None:
        with self._lock:
            if self._file is None:
                return
            entry = {"t": round(self._clock() - self._started, 3), "at": datetime.now().isoformat(timespec="milliseconds"),
                     "event": event, **_plain(fields)}
            try:
                self._file.write(json.dumps(entry, default=str) + "\n")
            except (OSError, ValueError):
                logger.exception("Auto flight log write failed")

    def record_change(self, key, event, **fields) -> None:
        """Record only when the value differs from the last one under `key` (avoids 10 lines/second)."""
        value = _plain(fields)
        with self._lock:
            if self._file is None or self._last.get(key) == value:
                return
            self._last[key] = value
        self.record(event, **fields)

    def stop(self) -> None:
        with self._lock:
            self._close_locked()

    def _close_locked(self):
        if self._file is not None:
            try:
                self._file.close()
            except OSError:
                logger.exception("Auto flight log close failed")
        self._file = None
