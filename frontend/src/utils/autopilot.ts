import { FLIGHT_MODE_UI } from "@/constants/tactical";
import type { AutopilotStatus } from "@/types";

/** True while Auto mode has the drone in the air (switching away then needs care). */
export function isAutopilotFlying(status: AutopilotStatus | null | undefined): boolean {
  return !!status && status.mode === "auto" && FLIGHT_MODE_UI.flyingPhases.includes(status.phase);
}

/** Similarity is a ranking score, not a probability; show it as a plain two-decimal number. */
export function formatMatchScore(similarity: number | null | undefined): string {
  return similarity == null || !Number.isFinite(similarity) ? "—" : similarity.toFixed(2);
}
