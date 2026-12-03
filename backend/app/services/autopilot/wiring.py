"""Where Auto mode's collaborators come from by default (tests inject their own).

Every default is resolved lazily, so importing the autopilot never starts vision or networking.
"""


def default_controller():
    from app.services.drone_control.controller import drone_movement_controller
    return drone_movement_controller


def default_sessions(channel):
    from app.services.streaming.channels import get_stream_session
    return get_stream_session(channel)


def default_reid():
    from app.services.reid.service import reid_service
    return reid_service


def default_start_video(controller, session_id, aerial_session):
    from app.services.drone_control.video import start_video
    return start_video(controller, session_id, aerial_session)


class Lazy:
    """Resolve a module-level singleton on first use, so importing never starts vision or networking."""

    def __init__(self, factory):
        self._factory, self._value = factory, None

    def __getattr__(self, name):
        if self._value is None:
            self._value = self._factory()
        return getattr(self._value, name)
