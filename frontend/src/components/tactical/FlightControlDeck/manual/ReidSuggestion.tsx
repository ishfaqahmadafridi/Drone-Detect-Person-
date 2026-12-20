import { DRONE_FOLLOW, DRONE_MOVEMENT } from "@/constants/tactical";
import type { ReidSuggestionProps } from "@/types";

export function ReidSuggestion({ suggestion, blocker, onFollow, onDismiss }: ReidSuggestionProps) {
  return (
    <div className={DRONE_FOLLOW.suggestClass} aria-label="Suspect re-identified">
      <strong>{DRONE_FOLLOW.suggestTitle}</strong>
      <span>Ground person {suggestion.ground_track_id} matches aerial person {suggestion.track_id} (score {suggestion.similarity?.toFixed(3)}). {DRONE_FOLLOW.suggestNote}</span>
      {blocker && <span>{DRONE_FOLLOW.startBlockers[blocker]}</span>}
      <div className={DRONE_FOLLOW.suggestActionsClass}>
        <button className={DRONE_MOVEMENT.buttonClass} disabled={!!blocker} onClick={() => onFollow(suggestion)}>
          {DRONE_FOLLOW.followSuspectLabel}
        </button>
        <button className={DRONE_MOVEMENT.buttonClass} onClick={onDismiss}>{DRONE_FOLLOW.dismissLabel}</button>
      </div>
    </div>
  );
}
