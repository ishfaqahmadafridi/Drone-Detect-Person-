import { useCallback, useEffect, useState } from "react";
import { droneControlApi } from "@/services/api/droneControlApi";
import { DroneMovementSocket } from "@/services/api/droneMovementSocket";
import { DRONE_MOVEMENT } from "@/constants/tactical";
import { createDroneControlSessionId, droneMovementAxes, neutralDroneAxes } from "@/utils/droneMovement";
import { controlBusy, inForeground } from "@/utils/droneControlGuards";
import { apiErrorMessage } from "@/utils/apiError";
import { useDroneControlRefs } from "./useDroneControlRefs";
import { useDroneEmergency } from "./useDroneEmergency";
import { useDroneFollowControl } from "./useDroneFollowControl";
import { useDroneKeyboard } from "./useDroneKeyboard";
import { useDroneVideo } from "./useDroneVideo";
import type { DroneControlContext, DroneControlStatus, DroneDirection, DroneManualAction } from "@/types";

/** Connection, flight actions and the movement heartbeat; video, emergency and follow live in their own hooks. */
export function useDroneMovement() {
  const [status, setStatus] = useState<DroneControlStatus | null>(null);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const [held, setHeld] = useState<DroneDirection[]>([]);
  const [ownsControl, setOwnsControl] = useState(false);
  const refs = useDroneControlRefs();

  const updateOwnership = useCallback((value: boolean) => {
    refs.owns.current = value;
    setOwnsControl(value);
  // eslint-disable-next-line react-hooks/exhaustive-deps -- `refs` holds stable ref objects
  }, []);

  const publish = useCallback(function publishInput() {
    refs.dirty.current = true;
    if (refs.inFlight.current || !refs.enabled.current) return;
    refs.dirty.current = false;
    // A reply that started before an emergency/connect/action describes stale state; drop it.
    const requestRevision = refs.revision.current;
    const acceptStatus = (result: DroneControlStatus) => {
      if (refs.mounted.current && requestRevision === refs.revision.current) {
        refs.followHeartbeat.current = result.control_mode === "autonomous";
        setStatus(result);
      }
    };
    const rejectInput = (err: unknown) => {
      if (requestRevision !== refs.revision.current) return;
      refs.enabled.current = false;
      refs.directions.current.clear();
      if (refs.mounted.current) {
        setHeld([]);
        updateOwnership(false);
        setError(apiErrorMessage(err));
      }
    };
    try {
      const axes = droneMovementAxes(refs.directions.current, DRONE_MOVEMENT.defaultPower);
      const nextSequence = ++refs.sequence.current;
      if (refs.movementSocket.current?.send(refs.session.current, nextSequence, axes, acceptStatus, rejectInput, refs.followHeartbeat.current)) return;
      refs.inFlight.current = droneControlApi.input(refs.session.current, nextSequence, axes, refs.followHeartbeat.current)
        .then(acceptStatus).catch(rejectInput).finally(() => {
          refs.inFlight.current = null;
          if (refs.dirty.current && refs.enabled.current) publishInput();
        });
    } catch (err) {
      rejectInput(err);
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps -- `refs` holds stable ref objects
  }, [updateOwnership]);

  const releaseAll = useCallback(() => {
    refs.directions.current.clear();
    if (refs.mounted.current) setHeld([]);
    publish();
  // eslint-disable-next-line react-hooks/exhaustive-deps -- `refs` holds stable ref objects
  }, [publish]);

  const context: DroneControlContext = { refs, setStatus, setError, setPending, setHeld, updateOwnership, publish, releaseAll };
  const camera = useDroneVideo(context);
  const emergency = useDroneEmergency(context);
  const follow = useDroneFollowControl(context);

  useEffect(() => {
    refs.mounted.current = true;
    let disposed = false;
    const requestRevision = refs.revision.current;
    void droneControlApi.status().then(result => {
      if (!disposed && requestRevision === refs.revision.current) setStatus(result);
    }).catch(err => {
      if (!disposed && requestRevision === refs.revision.current) setError(apiErrorMessage(err));
    });
    const blur = () => {
      refs.focused.current = false;
      refs.revision.current += 1; // Replies to pre-blur follow heartbeats must not restore autonomous mode.
      refs.followHeartbeat.current = false;
      releaseAll();
      refs.enabled.current = false;
    };
    // Resume the neutral heartbeat so a hovering drone is not auto-landed by Tello's 15 s no-command timeout.
    const focus = () => {
      refs.focused.current = true;
      if (refs.owns.current && !document.hidden && !controlBusy(refs)) { refs.enabled.current = true; publish(); }
    };
    const visibility = () => { if (document.hidden) blur(); };
    window.addEventListener("blur", blur);
    window.addEventListener("focus", focus);
    document.addEventListener("visibilitychange", visibility);
    const timer = setInterval(() => publish(), DRONE_MOVEMENT.heartbeatMs);
    return () => {
      disposed = true;
      refs.revision.current += 1;
      refs.followHeartbeat.current = false;
      releaseAll();
      refs.movementSocket.current?.close();
      refs.enabled.current = false;
      refs.mounted.current = false;
      clearInterval(timer);
      window.removeEventListener("blur", blur);
      window.removeEventListener("focus", focus);
      document.removeEventListener("visibilitychange", visibility);
    };
  // eslint-disable-next-line react-hooks/exhaustive-deps -- `refs` holds stable ref objects
  }, [publish, releaseAll]);

  const connect = async (confirmedLanded = false) => {
    if (controlBusy(refs)) return;
    const requestRevision = ++refs.revision.current;
    refs.busy.current = true;
    setPending(true);
    setError("");
    try {
      if (!refs.session.current) refs.session.current = createDroneControlSessionId();
      const result = await droneControlApi.connect(refs.session.current, confirmedLanded);
      if (!refs.mounted.current || requestRevision !== refs.revision.current) return;
      setStatus(result);
      updateOwnership(true);
      refs.movementSocket.current ??= new DroneMovementSocket();
      refs.movementSocket.current.connect(publish); // socket failure falls back to HTTP, not to lost control
      if (result.mode === "tello" && result.flight_state === "landed") await camera.startCamera();
      if (!refs.mounted.current || requestRevision !== refs.revision.current) return;
      refs.enabled.current = inForeground(refs);
      publish();
    } catch (err) {
      if (refs.mounted.current && requestRevision === refs.revision.current) setError(apiErrorMessage(err));
    }
    finally { refs.busy.current = false; if (refs.mounted.current) setPending(false); }
  };

  const action = async (value: DroneManualAction | "disconnect") => {
    if (controlBusy(refs)) return;
    refs.revision.current += 1;
    refs.busy.current = true;
    setPending(true);
    setError("");
    refs.followHeartbeat.current = false;
    releaseAll();
    // Socket replies to the pre-action neutral packet must not overwrite the action result.
    const requestRevision = ++refs.revision.current;
    refs.enabled.current = false;
    await refs.inFlight.current;
    try {
      if (!refs.mounted.current || requestRevision !== refs.revision.current) return;
      const result = value === "disconnect"
        ? await droneControlApi.disconnect(refs.session.current)
        : await droneControlApi.action(refs.session.current, value);
      if (!refs.mounted.current || requestRevision !== refs.revision.current) return;
      setStatus(result);
      updateOwnership(result.connected);
      if (!result.connected) refs.movementSocket.current?.close();
      refs.enabled.current = result.connected && inForeground(refs);
      publish();
    } catch (err) {
      if (refs.mounted.current && requestRevision === refs.revision.current) {
        setError(apiErrorMessage(err));
        updateOwnership(false);
        try {
          const latest = await droneControlApi.status();
          if (!refs.mounted.current || requestRevision !== refs.revision.current) return;
          setStatus(latest);
          if (!latest.connected) return;
          // A global connected flag does not establish ownership of this session.
          const verified = await droneControlApi.input(refs.session.current, ++refs.sequence.current, neutralDroneAxes());
          if (refs.mounted.current && requestRevision === refs.revision.current) {
            setStatus(verified);
            updateOwnership(verified.connected);
            refs.enabled.current = verified.connected && inForeground(refs);
            publish();
          }
        } catch { /* Keep the original action error when status is unavailable. */ }
      }
    } finally { refs.busy.current = false; if (refs.mounted.current) setPending(false); }
  };

  const press = (direction: DroneDirection) => {
    if (!ownsControl || status?.flight_state !== "airborne" || controlBusy(refs)) return;
    refs.enabled.current = true;
    refs.followHeartbeat.current = false;
    refs.directions.current.add(direction);
    setHeld([...refs.directions.current]);
    publish();
  };
  const release = (direction: DroneDirection) => {
    refs.directions.current.delete(direction);
    setHeld([...refs.directions.current]);
    publish();
  };
  useDroneKeyboard(ownsControl && status?.flight_state === "airborne", press, release);

  return {
    ...camera, ...emergency, ...follow,
    status, pending, error, held, ownsControl, connect, action, press, release, releaseAll,
  };
}
