import type { Detection } from "../common";

// ==========================================
// 3. Telemetry Cards Component Props
// ==========================================
export interface TelemetryCardsProps {
  viewMode?: "aerial" | "ground";
  layout?: "horizontal" | "grid";
}

export interface TelemetryCardTileProps {
  title: string;
  value: string;
  subText: string;
  isAlert?: boolean;
  onClick?: () => void;
}




export interface DetectedPersonsModalProps {
  isOpen: boolean;
  onClose: () => void;
  viewMode?: "aerial" | "ground";
}

export interface TelemetryCardMetrics {
  totalPersons: number;
  intrudersCount: number;
  fps: number;
  evidenceCount?: number;
}

export interface TelemetryCardDefinition extends TelemetryCardTileProps {
  id: string;
}

export interface PersonsModalHeaderProps {
  viewMode: "aerial" | "ground";
  onClose: () => void;
}

export interface PersonsMetricsRibbonProps {
  total: number;
  intruders: number;
  trackingMode: "auto" | "manual";
}

export interface PersonCardProps {
  person: Detection;
  selected: boolean;
  /** Present only when locking is possible (manual tracking on the ground camera). */
  onToggleLock?: () => void;
  lockPending: boolean;
}

export interface PersonsModalFooterProps {
  onClose: () => void;
}
