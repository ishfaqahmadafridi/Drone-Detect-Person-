import { useAppDispatch, useAppSelector } from "@/store";
import { setSelectedTargetIds } from "@/store/slices/telemetrySlice";

/** Live tracked persons plus the manual target lock; locking is ignored outside manual tracking. */
export function useDetectedTargets() {
  const dispatch = useAppDispatch();
  const { detections: rawDetections, selected_target_ids: rawSelectedIds, tracking_mode } = useAppSelector((state) => state.telemetry);
  const detections = rawDetections || [];
  const selectedTargetIds = rawSelectedIds || [];
  const manual = tracking_mode === "manual";

  const toggleTarget = (id: number) => {
    if (!manual) return;
    dispatch(setSelectedTargetIds(selectedTargetIds.includes(id)
      ? selectedTargetIds.filter((tid) => tid !== id)
      : [...selectedTargetIds, id]));
  };

  return {
    detections, selectedTargetIds, manual, toggleTarget,
    intrudersCount: detections.filter((d) => d.is_intruder).length,
  };
}
