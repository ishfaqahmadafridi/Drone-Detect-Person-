"""Build the operator-facing ReID status (targets, candidates and messages)."""
from dataclasses import asdict

from app.schemas.reid import ReIDCandidate, ReIDStatus, ReIDTarget
from app.services.reid.matching import rank_gallery

IDLE_MESSAGE = "Select a person in the ground panel to create a matching reference."
QUIET_STATUSES = frozenset({"error", "disabled", "loading"})


def _target(ref, gallery, ready, settings):
    candidates = []
    state = "collecting" if len(ref.frames) < settings.sequence_length else "searching"
    if ref.embedding is not None and ready:
        ranked = [match for match in rank_gallery(ref, gallery)
                  if match.similarity >= settings.min_similarity][:settings.top_k]
        candidates = [ReIDCandidate(rank=rank, **asdict(match)) for rank, match in enumerate(ranked, 1)]
        state = "candidates" if candidates else ("no_match" if gallery else "searching")
    return ReIDTarget(target_key=ref.key, ground_track_id=ref.track_id, image=ref.image,
                      samples=len(ref.frames), required_samples=settings.sequence_length,
                      state=state, candidates=candidates)


def build_status(*, status, message, references, gallery, aerial_count, selected_count,
                 inference_ms, generation, settings):
    targets = [_target(ref, gallery, status == "ready", settings) for ref in references.values()]
    if not targets and status not in QUIET_STATUSES:
        status, message = "idle", IDLE_MESSAGE
    if selected_count > settings.max_targets:
        message += f" ReID is limited to the first {settings.max_targets} selected ground IDs."
    return ReIDStatus(status=status, message=message, threshold_configured=settings.min_similarity > -1,
                      targets=targets, gallery_tracks=aerial_count, last_inference_ms=inference_ms,
                      generation=generation)
