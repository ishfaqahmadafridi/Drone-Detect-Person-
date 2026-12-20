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

export interface DetectedPersonsHeaderProps {
  isGround: boolean;
  onClose: () => void;
}

export interface DetectedPersonsMetricsProps {
  total: number;
  intruders: number;
  manual: boolean;
}

export interface DetectedPersonCardProps {
  target: Detection;
  index: number;
  isSelected: boolean;
  /** Manual tracking shows the lock button; autonomous tracking does not. */
  manual: boolean;
  onToggle: (id: number) => void;
}

export interface DetectedPersonsFooterProps {
  onClose: () => void;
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
