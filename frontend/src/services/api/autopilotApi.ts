import { apiClient } from "./client";
import { AUTOPILOT_API } from "@/constants/network";
import { DRONE_MOVEMENT } from "@/constants/tactical";
import type { AutopilotStatus, FlightMode } from "@/types";

// Switching to Manual waits for an in-progress take-off to finish handing over.
const controlRequest = { timeout: DRONE_MOVEMENT.controlTimeoutMs };

export const autopilotApi = {
  async status(signal?: AbortSignal): Promise<AutopilotStatus> {
    return (await apiClient.get<AutopilotStatus>(AUTOPILOT_API.status, { signal })).data;
  },
  async setMode(mode: FlightMode): Promise<AutopilotStatus> {
    return (await apiClient.post<AutopilotStatus>(AUTOPILOT_API.mode, { mode }, controlRequest)).data;
  },
  async emergency(): Promise<AutopilotStatus> {
    return (await apiClient.post<AutopilotStatus>(AUTOPILOT_API.emergency, undefined, controlRequest)).data;
  },
};
