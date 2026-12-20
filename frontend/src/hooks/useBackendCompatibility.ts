import { useEffect, useState } from "react";
import { healthApi } from "@/services/api/healthApi";
import { API_CONTRACT } from "@/constants/tactical";
import { isCompatibleBackend } from "@/utils/backendContract";

/** Checks once on load, on window focus and periodically. An unreachable backend is not "outdated" (the telemetry badge covers it). */
export function useBackendCompatibility() {
  const [outdated, setOutdated] = useState(false);
  const [backendVersion, setBackendVersion] = useState<number | null>(null);
  useEffect(() => {
    const controller = new AbortController();
    async function check() {
      try {
        const health = await healthApi.get(controller.signal);
        if (controller.signal.aborted) return;
        const reported = typeof health?.contract_version === "number" ? health.contract_version : null;
        setBackendVersion(reported);
        setOutdated(!isCompatibleBackend(reported, API_CONTRACT.expectedVersion));
      } catch { /* offline: leave the last verdict unchanged */ }
    }
    void check();
    const timer = setInterval(check, API_CONTRACT.recheckMs);
    window.addEventListener("focus", check);
    return () => { controller.abort(); clearInterval(timer); window.removeEventListener("focus", check); };
  }, []);
  return { outdated, backendVersion, expectedVersion: API_CONTRACT.expectedVersion };
}
