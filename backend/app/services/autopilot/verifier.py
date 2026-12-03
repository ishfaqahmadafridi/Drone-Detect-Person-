"""Decide when a drone track is the wall-camera person: score limit, clear winner, repeated wins."""
from collections import deque
from typing import Optional, Sequence

from app.core.config import AutopilotConfig
from app.services.reid.matching import RankedMatch


class MatchVerifier:
    def __init__(self, config: AutopilotConfig):
        self.config = config
        self._wins = deque(maxlen=config.confirm_window)

    def reset(self) -> None:
        self._wins.clear()

    def check(self, ranked: Sequence[RankedMatch], visible_ids) -> Optional[RankedMatch]:
        """Record one new ranking; return the winner once it has won enough recent checks.

        Ranking covers every recent drone track, so a better match that is out of view still
        blocks a weaker visible one; only a visible winner can be locked.
        """
        if not ranked:
            return None
        best = ranked[0]
        runner_up = ranked[1].similarity if len(ranked) > 1 else None
        passed = (best.similarity >= self.config.min_similarity
                  and (runner_up is None or best.similarity - runner_up >= self.config.min_margin)
                  and best.track_id in visible_ids)
        self._wins.append(best.track_key if passed else None)
        if passed and self._wins.count(best.track_key) >= self.config.confirm_required:
            return best
        return None
