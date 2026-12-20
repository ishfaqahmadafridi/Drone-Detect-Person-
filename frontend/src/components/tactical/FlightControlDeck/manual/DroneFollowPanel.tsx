import { DRONE_FOLLOW, DRONE_MOVEMENT } from "@/constants/tactical";
import { useDroneFollowTargets } from "@/hooks/useDroneFollowTargets";
import { useReID } from "@/hooks/useReID";
import { followModeLabel, followOptionKey, followOptionLabel, followStartBlocker, reidCandidateCards } from "@/utils/droneFollow";
import { AerialPersonPicker } from "./AerialPersonPicker";
import { FollowControlModes } from "./FollowControlModes";
import { ReidCandidatePicker } from "./ReidCandidatePicker";
import { ReidSuggestion } from "./ReidSuggestion";
import type { DroneFollowPanelProps } from "@/types";

export function DroneFollowPanel({ status, pending, ownsControl, onFollow }: DroneFollowPanelProps) {
  const connected = ownsControl && !!status?.connected;
  const targets = useDroneFollowTargets(connected);
  const reid = useReID(connected);
  const following = status?.control_mode === "autonomous";
  const suggestion = following ? null : targets.suggestion;
  const airborne = status?.flight_state === "airborne";
  const blocker = followStartBlocker({ connected, pending, airborne, canStart: targets.canStart });
  // A card carries its own person, so only connection, busy and takeoff can block it.
  const cardBlocker = followStartBlocker({ connected, pending, airborne, canStart: true });
  const cards = reidCandidateCards(targets.candidates, reid.status, DRONE_FOLLOW.maxCandidateCards);
  return (
    <section className={DRONE_FOLLOW.panelClass} aria-label="Autonomous person follow">
      {suggestion && <ReidSuggestion suggestion={suggestion} blocker={cardBlocker}
        onFollow={onFollow} onDismiss={targets.dismissSuggestion} />}
      <FollowControlModes following={following} connected={connected} pending={pending}
        blocker={blocker} onManual={() => onFollow(null)} onStart={() => onFollow(targets.selected)} />
      {connected && <AerialPersonPicker people={targets.people}
        selectedKey={targets.selectedKey} emptyMessage={targets.unavailableMessage} disabled={pending || following} onPick={targets.setSelectedKey} />}
      {connected && cards.length > 0 && <ReidCandidatePicker cards={cards} blocker={cardBlocker}
        lockedTrackId={following ? status?.follow?.target_id ?? null : null} onLock={onFollow} />}
      <p className={DRONE_MOVEMENT.mutedClass}>
        {followModeLabel(targets.selected, { manual: DRONE_FOLLOW.modeManual, reid: DRONE_FOLLOW.modeReid, none: DRONE_FOLLOW.modeNone })}
      </p>
      <label className={DRONE_MOVEMENT.sectionLabelClass} htmlFor="drone-follow-target">{DRONE_FOLLOW.reidSelectLabel}</label>
      <select id="drone-follow-target" className={DRONE_FOLLOW.selectClass} value={targets.selectedKey}
        disabled={!connected || pending || following} onChange={event => targets.setSelectedKey(event.target.value)}>
        <option value="">{DRONE_FOLLOW.reidSelectPlaceholder}</option>
        {targets.candidates.map(target => <option key={followOptionKey(target)} value={followOptionKey(target)}>
          {followOptionLabel(target)}
        </option>)}
      </select>
      <p role="status" className={DRONE_MOVEMENT.messageClass}>
        {following ? `Following aerial person ${status?.follow?.target_id}. ` : ""}
        {status?.follow?.reason ?? DRONE_FOLLOW.defaultReason}
      </p>
      <p className={DRONE_MOVEMENT.mutedClass}>{DRONE_FOLLOW.hint}</p>
      <p className={DRONE_MOVEMENT.mutedClass}>{DRONE_FOLLOW.limitation}</p>
      {connected && !targets.targets.length && <p className={DRONE_MOVEMENT.mutedClass}>
        {DRONE_FOLLOW.noTargets}
      </p>}
      {targets.error && <p role="alert" className={DRONE_MOVEMENT.errorClass}>{targets.error}</p>}
    </section>
  );
}
