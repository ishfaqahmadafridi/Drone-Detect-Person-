import type { Dispatch, MutableRefObject, SetStateAction } from "react";
import type { LucideIcon } from "lucide-react";
import type { DroneMovementSocket } from "@/services/api/droneMovementSocket";
import type { ReIDCandidate } from "./reid";

export type DroneDirection = "left" | "right" | "forward" | "backward" | "up" | "down" | "rotateLeft" | "rotateRight";
export type DroneManualAction = "takeoff" | "land" | "hover";

export interface DroneControlAxes {
  left_right: number;
  forward_back: number;
  up_down: number;
  yaw: number;
}

/** Latest Tello state broadcast; fields are null when the firmware omits them. */
export interface DroneTelemetry {
  battery_percent: number | null;
  height_cm: number | null;
  temperature_high_c: number | null;
  age_s: number;
  fresh: boolean;
}

export interface DroneControlStatus {
  mode: "simulation" | "tello";
  connected: boolean;
  flight_state: "landed" | "airborne" | "unknown";
  axes: DroneControlAxes;
  input_expired: boolean;
  error: string;
  telemetry?: DroneTelemetry | null;
  control_mode?: "manual" | "autonomous";
  follow?: DroneFollowStatus;
}

export interface DroneFollowStatus {
  state: "off" | "following" | "stopped";
  target_id: number | null;
  reason: string;
}

/** Why "Start autonomous follow" is not available right now; null means it can be pressed. */
export type FollowStartBlocker = "disconnected" | "busy" | "landed" | "no_target";

export interface DroneFollowAvailability {
  available: boolean;
  reason?: "source_not_live" | "no_fresh_frames" | null;
}

export interface DroneFollowTarget {
  target_key: string;
  track_id: number;
  confidence: number;
  /** False: listed for the operator, but too uncertain for the backend to steer the aircraft. */
  followable?: boolean;
  reid_target_key?: string | null;
  reid_track_key?: string | null;
  ground_track_id?: number | null;
  similarity?: number | null;
}

export interface DroneDirectionOption {
  direction: DroneDirection;
  label: string;
  axis: keyof DroneControlAxes;
  sign: number;
  /** KeyboardEvent.code that holds this direction. */
  key: string;
  keyLabel: string;
  icon: LucideIcon;
}

export interface DronePadLayout {
  label: string;
  /** Row-major 3x3 grid; null cells are empty. */
  cells: readonly (DroneDirection | null)[];
}

export interface DroneTelemetryTile {
  label: string;
  value: string;
  warn: boolean;
}

export interface DroneVideoStatus {
  requested: boolean;
  receiving: boolean;
  message: string;
}

export interface DroneMovementSocketReply {
  sequence?: number;
  status?: DroneControlStatus;
  error?: string;
}

export interface DroneMovementSocketPending {
  sequence: number;
  onStatus: (status: DroneControlStatus) => void;
  onError: (error: Error) => void;
}

/** Mutable control state shared by the drone hooks; refs, so async replies always read the latest value. */
export interface DroneControlRefs {
  session: MutableRefObject<string>;
  sequence: MutableRefObject<number>;
  directions: MutableRefObject<Set<DroneDirection>>;
  enabled: MutableRefObject<boolean>;
  mounted: MutableRefObject<boolean>;
  inFlight: MutableRefObject<Promise<void> | null>;
  dirty: MutableRefObject<boolean>;
  busy: MutableRefObject<boolean>;
  focused: MutableRefObject<boolean>;
  revision: MutableRefObject<number>;
  owns: MutableRefObject<boolean>;
  cameraBusy: MutableRefObject<boolean>;
  emergencyBusy: MutableRefObject<boolean>;
  movementSocket: MutableRefObject<DroneMovementSocket | null>;
  followHeartbeat: MutableRefObject<boolean>;
}

/** Everything a drone sub-hook needs from the main control hook. */
export interface DroneControlContext {
  refs: DroneControlRefs;
  setStatus: Dispatch<SetStateAction<DroneControlStatus | null>>;
  setError: Dispatch<SetStateAction<string>>;
  setPending: Dispatch<SetStateAction<boolean>>;
  setHeld: Dispatch<SetStateAction<DroneDirection[]>>;
  updateOwnership: (value: boolean) => void;
  publish: () => void;
  releaseAll: () => void;
}

/** A ReID match joined with its picture: one card the operator can lock onto. */
export interface ReidFollowCard {
  target: DroneFollowTarget;
  candidate: ReIDCandidate;
}
