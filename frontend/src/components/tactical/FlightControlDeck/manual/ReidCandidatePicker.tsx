import { DRONE_FOLLOW, DRONE_MOVEMENT } from "@/constants/tactical";
import { followOptionKey, isFollowable } from "@/utils/droneFollow";
import type { ReidCandidatePickerProps } from "@/types";

export function ReidCandidatePicker({ cards, blocker, lockedTrackId, onLock }: ReidCandidatePickerProps) {
  const blockerText = blocker ? DRONE_FOLLOW.startBlockers[blocker] : "";
  return (
    <div className={DRONE_FOLLOW.candidatesClass} role="group" aria-label={DRONE_FOLLOW.candidatesTitle}>
      <span className={DRONE_MOVEMENT.sectionLabelClass}>{DRONE_FOLLOW.candidatesTitle}</span>
      <div className={DRONE_FOLLOW.candidateGridClass}>
        {cards.map(({ target, candidate }) => {
          const locked = target.track_id === lockedTrackId;
          const steerable = isFollowable(target);
          return (
            <article key={followOptionKey(target)} className={`${DRONE_FOLLOW.candidateCardClass} ${steerable ? "" : DRONE_FOLLOW.pickerWeakClass}`}>
              <h4 className="font-semibold">#{candidate.rank} · Aerial ID {candidate.track_id}</h4>
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img className={DRONE_FOLLOW.candidateImageClass} src={candidate.image} alt={`Candidate aerial person ${candidate.track_id}`} />
              <p>{DRONE_FOLLOW.similarityLabel}: {candidate.similarity.toFixed(3)}</p>
              {!steerable && <p>{DRONE_FOLLOW.pickerWeakHint}</p>}
              <button type="button" className={`${DRONE_MOVEMENT.buttonClass} ${locked ? DRONE_FOLLOW.activeClass : ""}`}
                disabled={locked || !!blocker || !steerable} onClick={() => onLock(target)}>
                {locked ? DRONE_FOLLOW.lockedLabel : DRONE_FOLLOW.lockLabel}
              </button>
            </article>
          );
        })}
      </div>
      {blockerText && <p className={DRONE_MOVEMENT.mutedClass}>{blockerText}</p>}
    </div>
  );
}
