"""Connect stream events to cross-camera identity tracking."""


from pathlib import Path
from uuid import uuid4


def bind_reid(session, is_active=None):
    from app.services.reid.service import reid_service
    from app.services.drone_control.follow import follow_target_store
    session_key = uuid4().hex
    reid_service.set_hold(lambda: follow_target_store.steering)

    def active():
        return is_active is None or is_active()

    def view():
        return getattr(session, "fixed_view", None) or session.config.view_mode

    def observe(frame, detections, frame_idx, source_type, selected_ids):
        if active():
            reid_service.observe(view(), frame, detections,
                                 frame_idx, source_type, selected_ids,
                                 recorded_file=source_type == "file" and Path(session.source_provider.source_path).is_file())

    def invalidate():
        if active():
            reid_service.reset_channel(view())
            if view() == "aerial":
                follow_target_store.reset()

    def tracking_frame(payload, captured_at, identity):
        if active() and view() == "aerial":
            follow_target_store.publish(payload, captured_at, (session_key, identity))

    def commit(ids):
        if active() and view() == "ground":
            reid_service.select(ids)

    def freeze():
        if active() and view() == "ground":
            reid_service.freeze_ground()

    def resume():
        if active() and view() == "ground":
            reid_service.resume_ground()

    session.pipeline_processor.set_frame_observer(observe)
    session.frame_streamer.on_invalidate = invalidate
    session.frame_streamer.on_tracking_frame = tracking_frame
    selection = session.frame_streamer.selection
    selection.on_commit = commit
    selection.on_freeze = freeze
    selection.on_resume = resume
