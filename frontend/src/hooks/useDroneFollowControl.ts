import { droneControlApi } from "@/services/api/droneControlApi";
import { apiErrorMessage } from "@/utils/apiError";
import { neutralDroneAxes } from "@/utils/droneMovement";
import { controlBusy, inForeground } from "@/utils/droneControlGuards";
import type { DroneControlContext, DroneFollowTarget } from "@/types";

/** Start, restart or cancel autonomous follow; a lost or late reply can never leave the aircraft armed. */
export function useDroneFollowControl({ refs, setStatus, setError, setPending, setHeld, updateOwnership, publish }: DroneControlContext) {
  const { owns: ownsRef, busy: busyRef, enabled: enabledRef, followHeartbeat: followHeartbeatRef, directions: directionsRef, revision: revisionRef, movementSocket: movementSocketRef, inFlight: inFlightRef, mounted: mountedRef, session: sessionRef, sequence: sequenceRef, emergencyBusy: emergencyBusyRef } = refs;
  const setFollow = async (target: DroneFollowTarget | null) => {
    if (!ownsRef.current || controlBusy(refs)) return;
    busyRef.current = true;
    setPending(true);
    setError("");
    enabledRef.current = false;
    followHeartbeatRef.current = false;
    directionsRef.current.clear();
    setHeld([]);
    const requestRevision = ++revisionRef.current;
    movementSocketRef.current?.close(); // Discard pending replies from the previous control mode.
    await inFlightRef.current;
    try {
      if (!mountedRef.current || requestRevision !== revisionRef.current) return;
      const result = await droneControlApi.follow(sessionRef.current, ++sequenceRef.current, target);
      if (!mountedRef.current || requestRevision !== revisionRef.current || !inForeground(refs)) {
        // A start response arriving after blur/unmount must never arm an unattended aircraft.
        await droneControlApi.input(sessionRef.current, ++sequenceRef.current, neutralDroneAxes());
        return;
      }
      followHeartbeatRef.current = result.control_mode === "autonomous";
      setStatus(result);
    } catch (failure) {
      if (mountedRef.current && requestRevision === revisionRef.current) {
        setError(apiErrorMessage(failure));
        // Establish manual mode even if the follow reply was lost after the server accepted it.
        try {
          const latest = await droneControlApi.input(sessionRef.current, ++sequenceRef.current, neutralDroneAxes());
          if (mountedRef.current && requestRevision === revisionRef.current) setStatus(latest);
        } catch { updateOwnership(false); }
      }
    } finally {
      busyRef.current = false;
      if (mountedRef.current) setPending(false);
      if (mountedRef.current && requestRevision === revisionRef.current) {
        enabledRef.current = ownsRef.current && inForeground(refs) && !emergencyBusyRef.current;
        if (enabledRef.current) { movementSocketRef.current?.connect(publish); publish(); }
      }
    }
  };

  return { setFollow };
}
