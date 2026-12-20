import { useEffect, useRef, useState } from "react";
import type { RecordingChoice, ReIDStatus } from "@/types";
import { REID_API } from "@/constants/network";
import { reidApi } from "@/services/api/reidApi";
import { apiErrorMessage } from "@/utils/apiError";
import { useAppSelector } from "@/store";

/** `enabled` lets a panel poll only while it is useful (for example while the drone controls are connected). */
export function useReID(enabled = true) {
  const groundCameraId = useAppSelector(state => state.telemetry.primary_camera_ids.ground);
  const [status, setStatus] = useState<ReIDStatus | null>(null);
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  const mounted = useRef(false);
  const revision = useRef(0);

  useEffect(() => {
    mounted.current = true;
    if (!enabled) return () => { mounted.current = false; };
    let disposed = false;
    let timer: ReturnType<typeof setTimeout>;
    const controller = new AbortController();
    const poll = async () => {
      const requestRevision = revision.current;
      try {
        const result = await reidApi.status(controller.signal);
        if (!disposed && requestRevision === revision.current) {
          setStatus(result);
          setError("");
        }
      } catch (failure) {
        if (!disposed && requestRevision === revision.current) {
          setStatus(null); // Never display old candidates as current after a disconnect.
          setError(apiErrorMessage(failure));
        }
      }
      if (!disposed) timer = setTimeout(poll, REID_API.pollIntervalMs);
    };
    void poll();
    return () => { disposed = true; mounted.current = false; controller.abort(); clearTimeout(timer); };
  }, [enabled]);

  const reconnect = async () => {
    if (pending) return;
    const requestRevision = ++revision.current;
    setPending(true);
    try {
      const result = await reidApi.status();
      if (mounted.current && requestRevision === revision.current) { setStatus(result); setError(""); }
    } catch (failure) {
      if (mounted.current && requestRevision === revision.current) setError(apiErrorMessage(failure));
    } finally {
      if (mounted.current) setPending(false);
    }
  };

  const update = async (operation: () => Promise<ReIDStatus>) => {
    if (pending) return;
    revision.current += 1;
    setPending(true);
    try {
      const result = await operation();
      if (mounted.current) { setStatus(result); setError(""); }
    } catch (failure) {
      if (mounted.current) setError(apiErrorMessage(failure));
    } finally {
      revision.current += 1;
      if (mounted.current) setPending(false);
    }
  };
  const retry = () => update(reidApi.retry);
  const review = (action: "confirm" | "release", choice: RecordingChoice) =>
    update(() => reidApi.review(action, choice));
  return { status, error, pending, retry, reconnect, groundCameraId, review };
}
