"""The wall-camera person this mission is chasing, and the people it has given up on."""
from app.core.constants import TRACKING_MODE_AUTO, TRACKING_MODE_MANUAL, VIEW_GROUND
from app.services.autopilot.target_rule import choose_ground_target


class WallTarget:
    def __init__(self, sessions, state):
        self._sessions = sessions
        self._state = state
        self.reset()

    def reset(self) -> None:
        """Forget everything, including excluded people (a new Auto session)."""
        self.track_id = None
        self._selected_by_us = False
        self._excluded = set()

    def pick(self, ground_feed) -> bool:
        """Choose and lock a wall-camera person; True when one was chosen."""
        session = self._sessions(VIEW_GROUND)
        operator_ids = list(session.config.selected_target_ids)
        target = choose_ground_target(ground_feed.detections if ground_feed else (), operator_ids, self._excluded)
        if target is None:
            return False
        operator_choice = target in operator_ids
        if not operator_choice:
            session.set_tracking_mode(TRACKING_MODE_MANUAL, [target])  # Starts the person's ReID reference.
        self._selected_by_us = not operator_choice
        self.track_id = target
        self._state.set_target(target)
        return True

    def drop(self, exclude=False) -> None:
        """Let go of the person; `exclude` means never chase them again this session.

        The wall-camera lock is released only if Auto made it: an operator's choice is theirs.
        """
        if exclude and self.track_id is not None:
            self._excluded.add(self.track_id)
        if self._selected_by_us:
            self._sessions(VIEW_GROUND).set_tracking_mode(TRACKING_MODE_AUTO)
        self._selected_by_us = False
        self.track_id = None
        self._state.set_target()
