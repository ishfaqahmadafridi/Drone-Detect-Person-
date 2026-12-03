"""Is a person seen by the drone the wall-camera target? Feeds each new ReID ranking to the verifier."""
from app.services.autopilot.verifier import MatchVerifier


class IdentityCheck:
    def __init__(self, config, reid, state, log):
        self._reid = reid
        self._state = state
        self._log = log
        self._verifier = MatchVerifier(config)
        self._signature = None

    def fingerprint_ready(self, target) -> bool:
        ready, _ = self._reid.matches_for(target)
        return ready

    def reset(self) -> None:
        self._verifier.reset()
        self._signature = None

    def confirm(self, target, aerial):
        """The confirmed drone match for `target`, or None. Each ranking is counted only once."""
        if aerial is None or target is None:
            return None
        ready, ranked = self._reid.matches_for(target)
        if not ready or not ranked:
            return None
        signature = tuple((match.track_key, match.frame_idx) for match in ranked[:2])
        if signature == self._signature:
            return None  # No new evaluation since the last step.
        self._signature = signature
        self._state.set_similarity(ranked[0].similarity)
        confirmed = self._verifier.check(ranked, aerial.ids)
        self._log.record("match_check", best_track_id=ranked[0].track_id, best=ranked[0].similarity,
                         second=ranked[1].similarity if len(ranked) > 1 else None,
                         visible=sorted(aerial.ids), confirmed=confirmed is not None)
        return confirmed
