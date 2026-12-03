import type { LucideIcon } from "lucide-react";

/** Who flies the drone. Mirrors backend `app/schemas/autopilot.py`. */
export type FlightMode = "manual" | "auto";

export type AutopilotPhase =
  | "off" | "blocked" | "waiting" | "fingerprint" | "taking_off"
  | "searching" | "verifying" | "following" | "reacquiring" | "landing";

export type AutopilotCheckKey = "drone" | "drone_camera" | "wall_camera" | "matching" | "battery";

/** Visual tone of a mission phase. */
export type AutopilotTone = "idle" | "ready" | "active" | "warn";

export interface AutopilotCheck {
  key: AutopilotCheckKey;
  ok: boolean;
}

export interface AutopilotStatus {
  mode: FlightMode;
  phase: AutopilotPhase;
  message: string;
  checks: AutopilotCheck[];
  ground_target_id: number | null;
  locked_track_id: number | null;
  similarity: number | null;
  /** This Auto session's flight log file (Drone_FYP/runs/output/logs/autopilot). */
  log_file?: string | null;
}

export interface FlightModeOption {
  mode: FlightMode;
  label: string;
  description: string;
  icon: LucideIcon;
}

export interface AutopilotCheckCopy {
  label: string;
  /** What the operator can do when the check fails. */
  hint: string;
}
