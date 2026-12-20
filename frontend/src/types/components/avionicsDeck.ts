import type { DroneControlStatus, DroneDirection, DroneDirectionOption, DroneFollowTarget, FollowStartBlocker, DroneManualAction, DronePadLayout, DroneTelemetryTile, DroneVideoStatus, ReidFollowCard } from "../droneControl";

export interface DroneFollowPanelProps {
  status: DroneControlStatus | null;
  pending: boolean;
  ownsControl: boolean;
  onFollow: (target: DroneFollowTarget | null) => void;
}

export interface AerialModelSwitchProps {
  /** True while autonomous follow runs; the backend refuses a model change then. */
  following: boolean;
}

export interface ReidSuggestionProps {
  suggestion: DroneFollowTarget;
  /** Why follow cannot start right now (null = it can). */
  blocker: FollowStartBlocker | null;
  onFollow: (target: DroneFollowTarget) => void;
  onDismiss: () => void;
}

export interface FollowControlModesProps {
  following: boolean;
  connected: boolean;
  pending: boolean;
  /** Why Start is off (null = it can be pressed); shown to the operator instead of a silently dead button. */
  blocker: FollowStartBlocker | null;
  onManual: () => void;
  onStart: () => void;
}

export interface AerialPersonPickerProps {
  /** Directly selectable aerial people (no ReID key), already ordered most confident first. */
  people: DroneFollowTarget[];
  selectedKey: string;
  disabled: boolean;
  /** Why nobody is listed (overrides the generic empty text). */
  emptyMessage?: string;
  onPick: (key: string) => void;
}

export interface DronePadProps {
  pad: DronePadLayout;
  disabled: boolean;
  held: readonly DroneDirection[];
  onPress: (direction: DroneDirection) => void;
  onRelease: (direction: DroneDirection) => void;
}

export interface DroneStatusHeaderProps {
  status: DroneControlStatus | null;
  message: string;
}

export interface DroneTelemetryStripProps {
  tiles: readonly DroneTelemetryTile[];
}

export interface DroneFlightActionsProps {
  status: DroneControlStatus | null;
  pending: boolean;
  ownsControl: boolean;
  onConnect: (confirmedLanded?: boolean) => void;
  onAction: (action: DroneManualAction | "disconnect") => void;
}

export interface DroneCameraControlProps {
  video: DroneVideoStatus | null;
  videoError: string;
  videoPending: boolean;
  disabled: boolean;
  onStart: () => void;
}

export interface DroneEmergencyButtonProps {
  pending: boolean;
  onConfirm: () => void;
}

export interface DroneDirectionButtonProps {
  option: DroneDirectionOption;
  disabled: boolean;
  active: boolean;
  onPress: (direction: DroneDirection) => void;
  onRelease: (direction: DroneDirection) => void;
}

// ==========================================
// 8. Drone Flight & Avionics Component Props
// ==========================================
export interface DeviceDeckCardProps {
  viewMode?: "aerial" | "ground";
  onToggleTuning?: () => void;
  isTuningOpen?: boolean;
}

export interface ReidCandidatePickerProps {
  cards: ReidFollowCard[];
  /** Why follow cannot start right now (null = it can). */
  blocker: FollowStartBlocker | null;
  /** Aerial track currently being followed, if any. */
  lockedTrackId: number | null;
  onLock: (target: DroneFollowTarget) => void;
}
