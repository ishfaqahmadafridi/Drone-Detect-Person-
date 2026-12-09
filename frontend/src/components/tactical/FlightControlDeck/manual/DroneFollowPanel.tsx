import { DRONE_FOLLOW, DRONE_MOVEMENT } from "@/constants/tactical";
import { useDroneFollowTargets } from "@/hooks/useDroneFollowTargets";
import { followOptionKey, followOptionLabel } from "@/utils/droneFollow";
import type { DroneFollowPanelProps } from "@/types";

export function DroneFollowPanel({ status, pending, ownsControl, onFollow }: DroneFollowPanelProps) {
  const connected = ownsControl && !!status?.connected;
  const targets = useDroneFollowTargets(connected);
  const following = status?.control_mode === "autonomous";
  return (
    <section className={DRONE_FOLLOW.panelClass} aria-label="Autonomous person follow">
      <h3 className={DRONE_MOVEMENT.titleClass}>Control mode</h3>
      <div className={DRONE_FOLLOW.modesClass}>
        <button className={`${DRONE_MOVEMENT.buttonClass} ${!following ? DRONE_FOLLOW.activeClass : ""}`}
          aria-pressed={!following} disabled={!connected || pending} onClick={() => onFollow(null)}>
          Manual control
        </button>
        <button className={`${DRONE_MOVEMENT.buttonClass} ${following ? DRONE_FOLLOW.activeClass : ""}`}
          aria-pressed={following} disabled={!connected || pending || status?.flight_state !== "airborne" || !targets.selected}
          onClick={() => onFollow(targets.selected)}>
          {following ? "Restart follow" : "Start autonomous follow"}
        </button>
      </div>
      <label className={DRONE_MOVEMENT.sectionLabelClass} htmlFor="drone-follow-target">Person to follow</label>
      <select id="drone-follow-target" className={DRONE_FOLLOW.selectClass} value={targets.selectedKey}
        disabled={!connected || pending || following} onChange={event => targets.setSelectedKey(event.target.value)}>
        <option value="">Choose a visible aerial person or ReID candidate</option>
        {targets.targets.map(target => <option key={followOptionKey(target)} value={followOptionKey(target)}>
          {followOptionLabel(target)}
        </option>)}
      </select>
      <p role="status" className={DRONE_MOVEMENT.messageClass}>
        {following ? `Following aerial person ${status?.follow?.target_id}. ` : ""}
        {status?.follow?.reason ?? "Manual control selected."}
      </p>
      <p className={DRONE_MOVEMENT.mutedClass}>{DRONE_FOLLOW.hint}</p>
      <p className={DRONE_MOVEMENT.mutedClass}>{DRONE_FOLLOW.limitation}</p>
      {connected && !targets.targets.length && <p className={DRONE_MOVEMENT.mutedClass}>
        No fresh targets. Keep the aerial feed open; real flight requires the live Tello camera.
      </p>}
      {targets.error && <p role="alert" className={DRONE_MOVEMENT.errorClass}>{targets.error}</p>}
    </section>
  );
}
