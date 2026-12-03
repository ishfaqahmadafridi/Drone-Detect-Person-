import { useState } from "react";
import { useAppDispatch, useAppSelector } from "@/store";
import { setSelectedTargetIds } from "@/store/slices/telemetrySlice";
import { trackingApi } from "@/services/api/trackingApi";
import { apiErrorMessage } from "@/utils/apiError";
import { toggleId } from "@/utils/detectedPersons";
import type { StreamChannel } from "@/types";

/**
 * Live people for the persons dialog, plus target locking.
 * Locking goes through the backend (the source of truth that draws boxes and feeds ReID);
 * the store is updated only with what the backend confirms.
 */
export function useDetectedPersons(viewMode: StreamChannel) {
  const dispatch = useAppDispatch();
  const { detections, selected_target_ids, tracking_mode } = useAppSelector(state => state.telemetry);
  const [pendingId, setPendingId] = useState<number | null>(null);
  const [error, setError] = useState("");
  const people = detections ?? [];
  const selectedIds = selected_target_ids ?? [];
  // The backend only supports picking specific people on the ground camera.
  const canLock = tracking_mode === "manual" && viewMode === "ground";

  const toggleLock = async (id: number) => {
    if (!canLock || pendingId !== null) return;
    setPendingId(id);
    setError("");
    try {
      const result = await trackingApi.setMode("manual", toggleId(selectedIds, id), viewMode);
      dispatch(setSelectedTargetIds(result.selected_ids));
    } catch (failure) {
      setError(apiErrorMessage(failure));
    } finally {
      setPendingId(null);
    }
  };

  return {
    people, selectedIds, trackingMode: tracking_mode ?? "auto", canLock, pendingId, error, toggleLock,
    intruders: people.filter(person => person.is_intruder).length,
  };
}
