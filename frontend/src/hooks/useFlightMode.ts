import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { autopilotApi } from "@/services/api/autopilotApi";
import { AUTOPILOT_API } from "@/constants/network";
import { DRONE_MOVEMENT, FLIGHT_MODE_UI } from "@/constants/tactical";
import { apiErrorMessage } from "@/utils/apiError";
import { isAutopilotFlying } from "@/utils/autopilot";
import type { AutopilotStatus, FlightMode } from "@/types";

/**
 * Drone mode shared by Settings and the drone controls. The backend is the single source of
 * truth; one polled query (deduplicated by key) keeps every mounted view in sync.
 */
export function useFlightMode() {
  const queryClient = useQueryClient();
  const query = useQuery({
    queryKey: AUTOPILOT_API.queryKey,
    queryFn: ({ signal }) => autopilotApi.status(signal),
    refetchInterval: AUTOPILOT_API.pollIntervalMs,
  });
  // A poll that started before the switch must not land afterwards and show the old mode.
  const store = async (data: AutopilotStatus) => {
    await queryClient.cancelQueries({ queryKey: AUTOPILOT_API.queryKey });
    queryClient.setQueryData(AUTOPILOT_API.queryKey, data);
  };
  const modeMutation = useMutation({ mutationFn: autopilotApi.setMode, onSuccess: store });
  const emergencyMutation = useMutation({ mutationFn: autopilotApi.emergency, onSuccess: store });

  const status = query.data ?? null;
  const mode: FlightMode = status?.mode ?? FLIGHT_MODE_UI.defaultMode;
  const pending = modeMutation.isPending || emergencyMutation.isPending;
  const failure = modeMutation.error ?? emergencyMutation.error ?? query.error;

  /**
   * Proposal → approval → execute: Auto (and leaving Auto mid-flight) needs explicit consent.
   * Resolves true only when the backend has switched (Manual returns after the drone is released).
   */
  const changeMode = async (next: FlightMode, options: { confirmed?: boolean } = {}): Promise<boolean> => {
    if (next === mode || pending) return false;
    const prompt = next === "auto" ? FLIGHT_MODE_UI.confirmAuto
      : isAutopilotFlying(status) ? FLIGHT_MODE_UI.confirmManualFlying : null;
    if (prompt && !options.confirmed && !window.confirm(prompt)) return false;
    emergencyMutation.reset();
    try {
      const result = await modeMutation.mutateAsync(next);
      return result.mode === next;
    } catch {
      return false; // Shown through `error`.
    }
  };

  /** Never blocked by a mode switch in progress: it must work during a take-off. */
  const confirmEmergency = () => {
    if (emergencyMutation.isPending || !window.confirm(DRONE_MOVEMENT.emergencyConfirm)) return;
    emergencyMutation.mutate();
  };

  return {
    status, mode, pending,
    isAuto: mode === "auto",
    emergencyPending: emergencyMutation.isPending,
    isLoading: query.isLoading,
    error: failure ? apiErrorMessage(failure) : "",
    changeMode, confirmEmergency,
  };
}
