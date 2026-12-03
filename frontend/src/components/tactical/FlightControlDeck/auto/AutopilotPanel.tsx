import React from "react";
import type { AutopilotPanelProps } from "@/types";
import { FLIGHT_MODE_UI } from "@/constants/tactical";
import { DroneEmergencyButton } from "../manual/DroneEmergencyButton";
import { AutopilotStatusCard } from "./AutopilotStatusCard";

/** Drone controls while Auto flies: live status, EMERGENCY, and a one-click handover. */
export const AutopilotPanel: React.FC<AutopilotPanelProps> = ({ status, pending, emergencyPending, error, onTakeControl, onEmergency }) => (
  <div className="flex flex-col gap-3">
    <AutopilotStatusCard status={status} />
    <DroneEmergencyButton pending={emergencyPending} onConfirm={onEmergency} />
    <button type="button" className={FLIGHT_MODE_UI.takeControlClass} disabled={pending} onClick={onTakeControl}>
      {FLIGHT_MODE_UI.takeControlLabel}
    </button>
    {error && <p role="alert" className={FLIGHT_MODE_UI.errorClass}>{error}</p>}
  </div>
);

export default AutopilotPanel;
