"""Rank aerial tracklets against one ground reference. Shared by the ReID panel and the autopilot."""
from dataclasses import dataclass


@dataclass(frozen=True)
class RankedMatch:
    track_key: str
    track_id: int
    similarity: float
    image: str
    frame_idx: int
    seen_at: float


def rank_gallery(reference, gallery) -> list[RankedMatch]:
    """Best first (ties by track ID). Cosine similarity of L2-normalised vectors, clamped to [-1, 1]."""
    if reference.embedding is None:
        return []
    scored = [(max(-1.0, min(1.0, float(reference.embedding @ track.embedding))), track) for track in gallery
              if track.embedding is not None and reference.embedding.shape == track.embedding.shape]
    scored.sort(key=lambda pair: (-pair[0], pair[1].track_id))
    return [RankedMatch(track_key=track.key, track_id=track.track_id, similarity=round(score, 4),
                        image=track.embedding_image, frame_idx=track.embedding_frame_idx,
                        seen_at=track.embedding_seen_at) for score, track in scored]
