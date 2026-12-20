import { DRONE_FOLLOW, DRONE_MOVEMENT } from "@/constants/tactical";
import type { FollowControlModesProps } from "@/types";

export function FollowControlModes({ following, connected, pending, blocker, onManual, onStart }: FollowControlModesProps) {
  return (
    <>
      <h3 className={DRONE_MOVEMENT.titleClass}>{DRONE_FOLLOW.controlModeTitle}</h3>
      <div className={DRONE_FOLLOW.modesClass}>
        <button className={`${DRONE_MOVEMENT.buttonClass} ${!following ? DRONE_FOLLOW.activeClass : ""}`}
          aria-pressed={!following} disabled={!connected || pending} onClick={onManual}>
          {DRONE_FOLLOW.manualLabel}
        </button>
        <button className={`${DRONE_MOVEMENT.buttonClass} ${following ? DRONE_FOLLOW.activeClass : ""}`}
          aria-pressed={following} disabled={!!blocker} aria-describedby={DRONE_FOLLOW.blockerId} onClick={onStart}>
          {following ? DRONE_FOLLOW.restartLabel : DRONE_FOLLOW.startLabel}
        </button>
      </div>
      <p id={DRONE_FOLLOW.blockerId} className={DRONE_MOVEMENT.mutedClass}>
        {blocker ? DRONE_FOLLOW.startBlockers[blocker] : ""}
      </p>
    </>
  );
}
