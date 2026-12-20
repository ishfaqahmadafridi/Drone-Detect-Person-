import { useEffect, useState } from "react";
import { droneControlApi } from "@/services/api/droneControlApi";
import { DRONE_MOVEMENT } from "@/constants/tactical";
import { apiErrorMessage } from "@/utils/apiError";
import type { DroneControlContext, DroneVideoStatus } from "@/types";

/** Tello camera start and its status polling; independent of movement input. */
export function useDroneVideo({ refs, publish }: DroneControlContext) {
  const { cameraBusy: cameraBusyRef, emergencyBusy: emergencyBusyRef, enabled: enabledRef, inFlight: inFlightRef, mounted: mountedRef, session: sessionRef, owns: ownsRef, focused: focusedRef } = refs;
  const [video, setVideo] = useState<DroneVideoStatus | null>(null);
  const [videoError, setVideoError] = useState("");
  const [videoPending, setVideoPending] = useState(false);

  const startCamera = async () => {
    if (cameraBusyRef.current || emergencyBusyRef.current) return;
    cameraBusyRef.current = true;
    setVideoPending(true);
    setVideoError("");
    const resumeHeartbeat = enabledRef.current;
    enabledRef.current = false;
    await inFlightRef.current;
    try {
      if (!mountedRef.current || emergencyBusyRef.current) return;
      const result = await droneControlApi.startVideo(sessionRef.current);
      if (mountedRef.current) setVideo(result);
    } catch (err) {
      if (mountedRef.current) setVideoError(apiErrorMessage(err));
    } finally {
      cameraBusyRef.current = false;
      if (mountedRef.current) {
        setVideoPending(false);
        if (resumeHeartbeat && ownsRef.current && focusedRef.current && !document.hidden && !emergencyBusyRef.current) {
          enabledRef.current = true;
          publish();
        }
      }
    }
  };

  useEffect(() => {
    if (!video?.requested) return;
    let disposed = false;
    let fetching = false;
    const timer = setInterval(() => {
      if (fetching) return;
      fetching = true;
      void droneControlApi.videoStatus().then(result => {
        if (!disposed) { setVideo(result); setVideoError(""); }
      }).catch(err => {
        if (!disposed) setVideoError(apiErrorMessage(err));
      }).finally(() => { fetching = false; });
    }, DRONE_MOVEMENT.videoStatusIntervalMs);
    return () => { disposed = true; clearInterval(timer); };
  }, [video?.requested]);

  return { video, videoError, videoPending, startCamera };
}
