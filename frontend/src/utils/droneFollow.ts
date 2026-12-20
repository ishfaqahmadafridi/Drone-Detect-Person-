import type { DroneFollowTarget, FollowStartBlocker, ReidFollowCard, ReIDCandidate, ReIDStatus } from "@/types";

export function followOptionKey(target: DroneFollowTarget) {
  return `${target.target_key}:${target.reid_target_key ?? "direct"}:${target.reid_track_key ?? ""}`;
}

/** Only an explicit `false` blocks: an older backend that omits the flag still enforces the rule when follow starts. */
export function isFollowable(target: DroneFollowTarget) {
  return target.followable !== false;
}

/** A chosen person may start follow unless the backend marked them too uncertain to steer. */
export function canStartFollow(target: DroneFollowTarget | null) {
  return !!target && isFollowable(target);
}

/**
 * Default pick when the operator has not chosen: the strongest re-identified person if there is one,
 * otherwise the most confident steerable person. "" when nobody can be steered.
 */
export function topFollowableKey(targets: DroneFollowTarget[], minSimilarity = Infinity) {
  const top = bestReidSuggestion(targets, minSimilarity) ?? directPeople(targets).find(isFollowable);
  return top ? followOptionKey(top) : "";
}

/** True when the key names a ReID candidate (not a plain detection). */
export function isReidKey(targets: DroneFollowTarget[], key: string) {
  return reidCandidates(targets).some(item => followOptionKey(item) === key);
}

/** The single rule for "may follow start": the first unmet condition, so the UI can say why the button is off. */
export function followStartBlocker(state: { connected: boolean; pending: boolean; airborne: boolean; canStart: boolean }): FollowStartBlocker | null {
  if (!state.connected) return "disconnected";
  if (state.pending) return "busy";
  if (!state.airborne) return "landed";
  return state.canStart ? null : "no_target";
}

/** Directly selectable people (no ReID key), most confident first; ties broken by track number. */
export function directPeople(targets: DroneFollowTarget[]) {
  return targets.filter(item => !item.reid_target_key)
    .sort((a, b) => b.confidence - a.confidence || a.track_id - b.track_id);
}

export function reidCandidates(targets: DroneFollowTarget[]) {
  return targets.filter(item => !!item.reid_target_key);
}

/** The best ReID matches that have a picture, best first, so the operator can compare faces before locking. */
export function reidCandidateCards(targets: DroneFollowTarget[], status: ReIDStatus | null, limit: number): ReidFollowCard[] {
  const pictures = new Map<string, ReIDCandidate>(
    (status?.targets ?? []).flatMap(item => item.candidates).map((candidate): [string, ReIDCandidate] => [candidate.track_key, candidate]));
  return reidCandidates(targets)
    .flatMap(target => {
      const candidate = pictures.get(target.reid_track_key ?? "");
      return candidate ? [{ target, candidate }] : [];
    })
    .sort((a, b) => (b.target.similarity ?? -Infinity) - (a.target.similarity ?? -Infinity))
    .slice(0, limit);
}

/** Highest-scoring ReID candidate at or above the threshold; never a direct (non-ReID) selection. */
export function bestReidSuggestion(targets: DroneFollowTarget[], minSimilarity: number) {
  let best: DroneFollowTarget | null = null;
  for (const target of targets) {
    if (!isFollowable(target) || !target.reid_target_key || target.similarity == null || target.similarity < minSimilarity) continue;
    if (!best || target.similarity > (best.similarity ?? -Infinity)) best = target;
  }
  return best;
}

export function followModeLabel(target: DroneFollowTarget | null, labels: { manual: string; reid: string; none: string }) {
  if (!target) return labels.none;
  return target.reid_target_key ? labels.reid : labels.manual;
}

export function personChipLabel(target: DroneFollowTarget) {
  return `Person ${target.track_id} · ${Math.round(target.confidence * 100)}%`;
}

export function followOptionLabel(target: DroneFollowTarget) {
  return target.reid_target_key
    ? `ReID: ground ${target.ground_track_id} → aerial ${target.track_id} (${target.similarity?.toFixed(3)})`
    : `Aerial person ${target.track_id}`;
}
