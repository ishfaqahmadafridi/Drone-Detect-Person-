import type { AutopilotCheck, AutopilotStatus, FlightMode } from "../autopilot";

export interface FlightModeSelectorProps {
  value: FlightMode;
  disabled: boolean;
  onChange: (mode: FlightMode) => void;
}

export interface AutopilotChecklistProps {
  checks: readonly AutopilotCheck[];
}

export interface AutopilotStatusCardProps {
  status: AutopilotStatus;
}

export interface AutopilotPanelProps {
  status: AutopilotStatus;
  pending: boolean;
  emergencyPending: boolean;
  error: string;
  onTakeControl: () => void;
  onEmergency: () => void;
}
