import { useState } from "react";
import { droneControlApi } from "@/services/api/droneControlApi";
import { DRONE_MOVEMENT } from "@/constants/tactical";
import { apiErrorMessage } from "@/utils/apiError";
import type { DroneControlContext } from "@/types";

export function useDroneEmergency({ refs, setStatus, setError, releaseAll }: DroneControlContext) {
  const { session: sessionRef, emergencyBusy: emergencyBusyRef, revision: revisionRef, followHeartbeat: followHeartbeatRef, enabled: enabledRef, mounted: mountedRef } = refs;
  const [emergencyPending, setEmergencyPending] = useState(false);

  /** Deliberately ignores `busy`: it must work while a takeoff/land is still awaiting its ack. */
  const emergencyStop = async () => {
    if (!sessionRef.current || emergencyBusyRef.current) return;
    emergencyBusyRef.current = true;
    revisionRef.current += 1;
    followHeartbeatRef.current = false;
    setEmergencyPending(true);
    enabledRef.current = false; // Before releaseAll, so it cannot start a racing heartbeat.
    releaseAll();
    try {
      const result = await droneControlApi.emergency(sessionRef.current);
      // Heartbeats issued while this was in flight (e.g. a focus event after the confirm dialog)
      // may have been answered before the backend processed the stop; invalidate them.
      revisionRef.current += 1;
      if (mountedRef.current) { setStatus(result); setError(result.error); }
    } catch (err) {
      if (mountedRef.current) setError(apiErrorMessage(err));
    } finally {
      emergencyBusyRef.current = false;
      if (mountedRef.current) setEmergencyPending(false);
    }
  };

  const confirmEmergencyStop = () => {
    if (window.confirm(DRONE_MOVEMENT.emergencyConfirm)) void emergencyStop();
  };

  return { emergencyPending, emergencyStop, confirmEmergencyStop };
}
