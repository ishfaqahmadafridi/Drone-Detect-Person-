import { useCallback, useEffect, useState } from "react";
import { streamApi } from "@/services/api/streamApi";
import { apiErrorMessage } from "@/utils/apiError";
import type { AerialModelOption, AerialModelResponse } from "@/types";

export function useAerialModel() {
  const [options, setOptions] = useState<AerialModelOption[]>([]);
  const [active, setActive] = useState("");
  const [pending, setPending] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  // A backend without the aerial-model endpoint (or a proxy error page) yields no options: show nothing, never crash.
  const apply = useCallback((result: Partial<AerialModelResponse> | null | undefined) => {
    setOptions(Array.isArray(result?.options) ? result.options : []);
    setActive(result?.active ?? "");
  }, []);
  useEffect(() => {
    let cancelled = false;
    streamApi.getAerialModel()
      .then(result => { if (!cancelled) apply(result); })
      .catch(failure => { if (!cancelled) setError(apiErrorMessage(failure)); });
    return () => { cancelled = true; };
  }, [apply]);
  const select = useCallback(async (profile: string) => {
    setPending(true); setError(""); setMessage("");
    try {
      const result = await streamApi.setAerialModel(profile);
      apply(result); setMessage(result?.message ?? "");
    } catch (failure) {
      setError(apiErrorMessage(failure));
    } finally {
      setPending(false);
    }
  }, [apply]);
  return { options, active, pending, message, error, select };
}
