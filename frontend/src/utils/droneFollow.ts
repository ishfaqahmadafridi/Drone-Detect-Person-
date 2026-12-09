import type { DroneFollowTarget } from "@/types";

export function followOptionKey(target: DroneFollowTarget) {
  return `${target.target_key}:${target.reid_target_key ?? "direct"}:${target.reid_track_key ?? ""}`;
}

export function followOptionLabel(target: DroneFollowTarget) {
  return target.reid_target_key
    ? `ReID: ground ${target.ground_track_id} → aerial ${target.track_id} (${target.similarity?.toFixed(3)})`
    : `Select directly: aerial person ${target.track_id}`;
}
