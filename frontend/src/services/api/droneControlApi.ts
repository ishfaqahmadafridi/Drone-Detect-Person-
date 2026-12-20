import { apiClient } from "./client";
import { DRONE_CONTROL_PATHS } from "@/constants/network";
import { DRONE_MOVEMENT } from "@/constants/tactical";
import type { DroneControlAxes, DroneControlStatus, DroneFollowAvailability, DroneFollowTarget, DroneManualAction, DroneVideoStatus } from "@/types";

const controlRequest = { timeout: DRONE_MOVEMENT.controlTimeoutMs };

export const droneControlApi = {
  async followTargets(signal?: AbortSignal) {
    return (await apiClient.get<DroneFollowTarget[]>(DRONE_CONTROL_PATHS.followTargets, { signal })).data;
  },
  async followAvailability(signal?: AbortSignal) {
    return (await apiClient.get<DroneFollowAvailability>(DRONE_CONTROL_PATHS.followAvailability, { signal })).data;
  },
  async follow(sessionId: string, sequence: number, target: DroneFollowTarget | null) {
    return (await apiClient.post<DroneControlStatus>(DRONE_CONTROL_PATHS.follow, {
      session_id: sessionId, sequence, target_key: target?.target_key ?? null,
      reid_target_key: target?.reid_target_key ?? null, reid_track_key: target?.reid_track_key ?? null,
    }, { timeout: DRONE_MOVEMENT.requestTimeoutMs })).data;
  },
  async startVideo(sessionId: string) {
    return (await apiClient.post<DroneVideoStatus>(DRONE_CONTROL_PATHS.video, { session_id: sessionId }, controlRequest)).data;
  },
  async videoStatus() {
    return (await apiClient.get<DroneVideoStatus>(DRONE_CONTROL_PATHS.video)).data;
  },
  async status() {
    return (await apiClient.get<DroneControlStatus>(DRONE_CONTROL_PATHS.status, controlRequest)).data;
  },
  async connect(sessionId: string, confirmedLanded = false) {
    return (await apiClient.post<DroneControlStatus>(DRONE_CONTROL_PATHS.connect, { session_id: sessionId, confirmed_landed: confirmedLanded }, controlRequest)).data;
  },
  async input(sessionId: string, sequence: number, axes: DroneControlAxes, followHeartbeat = false) {
    return (await apiClient.post<DroneControlStatus>(DRONE_CONTROL_PATHS.input,
      { session_id: sessionId, sequence, axes, ...(followHeartbeat ? { follow_heartbeat: true } : {}) }, { timeout: DRONE_MOVEMENT.requestTimeoutMs })).data;
  },
  async action(sessionId: string, action: DroneManualAction) {
    return (await apiClient.post<DroneControlStatus>(DRONE_CONTROL_PATHS.action, { session_id: sessionId, action }, controlRequest)).data;
  },
  async emergency(sessionId: string) {
    return (await apiClient.post<DroneControlStatus>(DRONE_CONTROL_PATHS.emergency, { session_id: sessionId }, controlRequest)).data;
  },
  async disconnect(sessionId: string) {
    return (await apiClient.post<DroneControlStatus>(DRONE_CONTROL_PATHS.disconnect, { session_id: sessionId }, controlRequest)).data;
  },
};
