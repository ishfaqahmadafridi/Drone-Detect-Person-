"""Session-scoped retrieval coordinator shared by the two explicit camera channels.

The video pipeline only supplies clean crops. A background thread snapshots short
tracklets and calls one inference process. Reference sequences stop changing once full,
so a later tracking error cannot silently rewrite the selected person's identity.
"""
import logging
import threading
import time
from collections import deque
from dataclasses import replace

from app.core.config import WORKER_SHUTDOWN_SECONDS, ReIDConfig
from app.services.reid.crops import normalized_embedding
from app.services.reid.matching import rank_gallery
from app.services.reid.sampling import copy_reference, expire_tracks, sample_tracks
from app.services.reid.scheduling import apply_embedding, encoding_jobs
from app.services.reid.status_report import build_status
from app.services.reid.tracklets import Tracklet
from app.services.reid.worker import ModelWorker

logger = logging.getLogger(__name__)


class ReIDService:
    def __init__(self, settings=None, worker_factory=ModelWorker, background=True):
        self.settings = settings or ReIDConfig()
        self._worker_factory = worker_factory
        self._background = background
        self._lock = threading.RLock()
        self._wake = threading.Event()
        self._stop = threading.Event()
        self._thread = None
        self._worker = None
        self._tracks = {"ground": {}, "aerial": {}}
        self._references = {}
        self._frozen_ground = {}
        self._selected_ids = set()
        self._generation = 0
        self._inference_ms = None
        self._status = "idle" if self.settings.enabled else "disabled"
        self._message = ("Select a person in a real ground feed to begin." if self.settings.enabled
                         else "ReID is disabled. Detection and person selection remain available.")

    def select(self, selected_ids):
        """Called under the ground frame lock when operator selection changes."""
        with self._lock:
            ids = set(selected_ids)
            if ids == self._selected_ids:
                return
            self._generation += 1
            self._selected_ids = ids
            active_ids = sorted(ids)[:self.settings.max_targets]
            self._references = {pid: ref for pid, ref in self._references.items() if pid in active_ids}
            for pid in active_ids:
                if pid not in self._references:
                    ref = Tracklet(pid, deque(maxlen=self.settings.sequence_length))
                    self._references[pid] = ref
                    self._collect_reference(ref, self._frozen_ground.get(pid) or self._tracks["ground"].get(pid))
            self._frozen_ground.clear()
            self._wake.set()

    def freeze_ground(self):
        """Retain sampled crops while the operator considers a frozen frame."""
        with self._lock:
            self._frozen_ground = {
                pid: replace(track, frames=deque(track.frames, maxlen=self.settings.sequence_length))
                for pid, track in self._tracks["ground"].items()
            }

    def resume_ground(self):
        with self._lock:
            self._frozen_ground.clear()

    def _collect_reference(self, ref, track):
        copy_reference(ref, track, self.settings.sequence_length)

    def reset_channel(self, channel):
        with self._lock:
            self._generation += 1
            self._tracks[channel].clear()
            if channel == "ground":
                self._references.clear()
                self._frozen_ground.clear()
                self._selected_ids.clear()
            self._wake.set()

    def _expire(self, now):
        expire_tracks(self._tracks, now, self.settings.track_ttl_seconds)

    def observe(self, channel, frame, detections, frame_idx, source_type, selected_ids):
        """Cheap sampled work only; synthetic fallback never generates identity matches."""
        if not self.settings.enabled or self._stop.is_set():
            return
        with self._lock:
            now = time.monotonic()
            self._expire(now)
            if source_type == "synthetic":
                if self._tracks[channel] or (channel == "ground" and self._references):
                    self.reset_channel(channel)
                return
            tracks = self._tracks[channel]
            # A selected ground reference is never evicted to admit a newcomer.
            protected = self._selected_ids if channel == "ground" else set()
            sample_tracks(tracks, frame, detections, frame_idx, self._selected_ids, protected, self.settings, now)
            if channel == "ground":
                self.select(selected_ids)
                for pid, ref in self._references.items():
                    self._collect_reference(ref, tracks.get(pid))
            if self._background and self._thread is None:
                self._thread = threading.Thread(target=self._run, daemon=True, name="reid-scheduler")
                self._thread.start()
            self._wake.set()

    def process_once(self):
        """One bounded inference batch; also used by deterministic CPU-only contract tests."""
        with self._lock:
            self._expire(time.monotonic())
            if self._stop.is_set() or self._status in ("disabled", "error"):
                return
            generation = self._generation
            jobs = encoding_jobs(self._references, self._tracks["aerial"], self.settings, time.monotonic())
            if not jobs:
                return
            if self._worker is None:
                self._status, self._message = "loading", f"Loading X-TFCLIP on {self.settings.device}..."
        try:
            with self._lock:
                if self._stop.is_set():
                    return
                needs_start = self._worker is None
                if needs_start:
                    self._worker = self._worker_factory(self.settings)
                worker = self._worker
            if needs_start:
                worker.start()
            started = time.monotonic()
            output = worker.encode([job.frames for job in jobs], [job.channel for job in jobs])
            if len(output) != len(jobs):
                raise ValueError("Model returned an unexpected embedding batch size")
            embeddings = [normalized_embedding(vector) for vector in output]
            if len({vector.shape for vector in embeddings}) != 1:
                raise ValueError("Model returned inconsistent embedding dimensions")
            with self._lock:
                if self._stop.is_set():
                    return
                self._status, self._message = "ready", "Appearance candidates require operator review. Scores are not probabilities."
                self._inference_ms = round((time.monotonic() - started) * 1000, 1)
                if generation != self._generation:
                    return  # A source/selection changed while inference was running.
                for job, embedding in zip(jobs, embeddings):
                    tracks = self._references if job.channel == "ground" else self._tracks["aerial"]
                    track = tracks.get(job.track_id)
                    if track is None or track.key != job.key:
                        continue
                    apply_embedding(track, job, embedding, time.monotonic())
        except Exception as exc:
            if self._stop.is_set():
                return
            logger.exception("ReID inference failed; detection continues")
            if self._worker:
                self._worker.close()
                self._worker = None
            with self._lock:
                self._status, self._message = "error", str(exc)

    def _run(self):
        try:
            while not self._stop.is_set():
                self._wake.wait(timeout=self.settings.update_seconds)
                self._wake.clear()
                if not self._stop.is_set():
                    self.process_once()
        finally:
            if self._worker:
                self._worker.close()
                self._worker = None

    def retry(self):
        with self._lock:
            if self.settings.enabled and self._status == "error":
                self._status, self._message = "idle", "Retry queued; waiting for complete person sequences."
                self._wake.set()
        return self.snapshot()

    @property
    def available(self):
        """True while matching can run (enabled and not failed)."""
        with self._lock:
            return self.settings.enabled and self._status not in ("disabled", "error")

    def _gallery(self, now):
        return [track for track in self._tracks["aerial"].values()
                if track.embedding is not None and now - track.embedding_time <= self.settings.track_ttl_seconds]

    def matches_for(self, ground_track_id):
        """(fingerprint_ready, ranked aerial matches) for one selected ground person, best first."""
        with self._lock:
            now = time.monotonic()
            self._expire(now)
            ref = self._references.get(ground_track_id)
            if ref is None or ref.embedding is None or self._status != "ready":
                return False, []
            return True, rank_gallery(ref, self._gallery(now))

    def snapshot(self):
        with self._lock:
            now = time.monotonic()
            self._expire(now)
            return build_status(status=self._status, message=self._message, references=self._references,
                                gallery=self._gallery(now), aerial_count=len(self._tracks["aerial"]),
                                selected_count=len(self._selected_ids), inference_ms=self._inference_ms,
                                generation=self._generation, settings=self.settings)

    def close(self):
        with self._lock:
            self._stop.set()
            worker = self._worker
        self._wake.set()
        # Terminate an in-flight inference process before joining the scheduler.
        if worker:
            worker.close()
        if self._thread:
            self._thread.join(timeout=WORKER_SHUTDOWN_SECONDS)
        with self._lock:
            for tracks in self._tracks.values():
                tracks.clear()
            self._references.clear()
            self._frozen_ground.clear()
            self._selected_ids.clear()


reid_service = ReIDService()
