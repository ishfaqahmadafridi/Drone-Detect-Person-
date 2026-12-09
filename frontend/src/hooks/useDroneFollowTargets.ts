import { useEffect, useState } from "react";
import { droneControlApi } from "@/services/api/droneControlApi";
import { DRONE_FOLLOW } from "@/constants/tactical";
import { apiErrorMessage } from "@/utils/apiError";
import { followOptionKey } from "@/utils/droneFollow";
import type { DroneFollowTarget } from "@/types";

export function useDroneFollowTargets(connected: boolean) {
  const [targets, setTargets] = useState<DroneFollowTarget[]>([]);
  const [selectedKey, setSelectedKey] = useState("");
  const [error, setError] = useState("");
  useEffect(() => {
    if (!connected) return;
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    async function poll() {
      try {
        const result = await droneControlApi.followTargets(controller.signal);
        if (!controller.signal.aborted) { setTargets(result); setError(""); }
      } catch (failure) {
        if (!controller.signal.aborted) { setTargets([]); setError(apiErrorMessage(failure)); }
      } finally {
        if (!controller.signal.aborted) timer = setTimeout(poll, DRONE_FOLLOW.targetsPollMs);
      }
    }
    void poll();
    return () => { controller.abort(); clearTimeout(timer); };
  }, [connected]);
  const available = connected ? targets : [];
  const selected = available.find(item => followOptionKey(item) === selectedKey) ?? null;
  return { targets: available, selected, selectedKey: selected ? selectedKey : "", setSelectedKey, error };
}
