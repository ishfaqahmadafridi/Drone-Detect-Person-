"""Which tracklets need a (new) X-TFCLIP embedding next."""
from app.services.reid.tracklets import EncodingJob


def encoding_jobs(references, aerial_tracks, settings, now):
    """The ground query is encoded once; aerial tracks are refreshed fairly (oldest first)."""
    sources = [("ground", ref) for ref in references.values() if ref.embedding is None]
    if references:
        sources += [("aerial", track) for track in sorted(aerial_tracks.values(), key=lambda t: t.last_encoded)]
    jobs = []
    for channel, track in sources:
        if len(track.frames) < settings.sequence_length:
            continue
        if track.version == track.encoded_version or now - track.last_encoded < settings.update_seconds:
            continue
        jobs.append(EncodingJob(channel, track.track_id, track.key, track.version, tuple(track.frames),
                                track.image, track.frame_idx, track.last_sample, track.seen_at))
        if len(jobs) >= settings.batch_size:
            break
    return jobs


def apply_embedding(track, job, embedding, now):
    track.embedding, track.encoded_version = embedding, job.version
    track.last_encoded = now
    track.embedding_time, track.embedding_seen_at = job.last_seen, job.seen_at
    track.embedding_image, track.embedding_frame_idx = job.image, job.frame_idx
