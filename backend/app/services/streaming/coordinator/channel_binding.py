"""Connect a channel's stream events to cross-camera identity tracking and the autopilot.

The pipeline has one clean-frame observer slot; this binding fans it out so neither consumer
needs its own video loop.
"""
import logging


def bind_channel(session, is_active=None, autopilot=True):
    from app.services.reid.service import reid_service
    from app.services.autopilot.service import autopilot_service

    def active():
        return is_active is None or is_active()

    def view():
        return getattr(session, "fixed_view", None) or session.config.view_mode

    def observe(frame, detections, frame_idx, source_type, selected_ids):
        if not active():
            return
        if autopilot:
            try:
                autopilot_service.observe(view(), frame, detections, source_type)
            except Exception:
                logging.exception("Autopilot frame hook failed; detection continues")
        reid_service.observe(view(), frame, detections,
                             frame_idx, source_type, selected_ids)

    def invalidate():
        if active():
            reid_service.reset_channel(view())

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
    selection = session.frame_streamer.selection
    selection.on_commit = commit
    selection.on_freeze = freeze
    selection.on_resume = resume
