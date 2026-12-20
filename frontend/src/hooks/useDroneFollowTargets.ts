import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { droneControlApi } from "@/services/api/droneControlApi";
import { DRONE_FOLLOW } from "@/constants/tactical";
import { apiErrorMessage } from "@/utils/apiError";
import { bestReidSuggestion, canStartFollow, directPeople, followOptionKey, isReidKey, reidCandidates, topFollowableKey } from "@/utils/droneFollow";
import type { DroneFollowAvailability, DroneFollowTarget } from "@/types";

export function useDroneFollowTargets(connected: boolean) {
  const [targets, setTargets] = useState<DroneFollowTarget[]>([]);
  const [selectedKey, setSelectedKey] = useState("");
  const operatorPicked = useRef(false);
  const lastSeenAt = useRef(0);
  const [error, setError] = useState("");
  const [availability, setAvailability] = useState<DroneFollowAvailability | null>(null);
  const [dismissedKey, setDismissedKey] = useState("");
  useEffect(() => {
    if (!connected) return;
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    async function poll() {
      try {
        const result = await droneControlApi.followTargets(controller.signal);
        // The reason is advisory: an older backend without the endpoint must not break the picker.
        const reason = result.length ? null : await droneControlApi.followAvailability(controller.signal).catch(() => null);
        if (result.length) lastSeenAt.current = Date.now();
        // One slow or empty detection must not wipe the list and the operator's pick.
        const holding = !result.length && Date.now() - lastSeenAt.current < DRONE_FOLLOW.targetHoldMs;
        if (!controller.signal.aborted && !holding) {
          setTargets(result); setAvailability(reason); setError("");
          // Keep the operator's pick, or an auto-picked ReID match, while that person is in view. Otherwise
          // default to the strongest re-identified person, then the most confident steerable one.
          // Latching stops the pick flipping between near-equal scores.
          setSelectedKey(key => {
            const inView = result.some(item => followOptionKey(item) === key);
            const top = topFollowableKey(result, DRONE_FOLLOW.suggestMinSimilarity);
            // A plain auto-pick yields only to a re-identified person; everything else stays put.
            if (inView && (operatorPicked.current || isReidKey(result, key) || !isReidKey(result, top))) return key;
            operatorPicked.current = false;
            return top;
          });
        }
      } catch (failure) {
        if (!controller.signal.aborted) { setTargets([]); setSelectedKey(""); setError(apiErrorMessage(failure)); }
      } finally {
        if (!controller.signal.aborted) timer = setTimeout(poll, DRONE_FOLLOW.targetsPollMs);
      }
    }
    void poll();
    return () => { controller.abort(); clearTimeout(timer); };
  }, [connected]);
  const pick = useCallback((key: string) => { operatorPicked.current = true; setSelectedKey(key); }, []);
  const available = useMemo(() => (connected ? targets : []), [connected, targets]);
  const people = useMemo(() => directPeople(available), [available]);
  const selected = available.find(item => followOptionKey(item) === selectedKey) ?? null;
  // "Suspect re-identified" prompt: the best strong ReID match, unless the operator dismissed that exact match.
  const strongest = bestReidSuggestion(available, DRONE_FOLLOW.suggestMinSimilarity);
  const suggestion = strongest && followOptionKey(strongest) !== dismissedKey ? strongest : null;
  const dismissSuggestion = () => { if (strongest) setDismissedKey(followOptionKey(strongest)); };
  const candidates = useMemo(() => reidCandidates(available), [available]);
  return { targets: available, people, candidates, canStart: canStartFollow(selected), selected, selectedKey: selected ? selectedKey : "", setSelectedKey: pick, error, unavailableMessage: availability?.reason ? DRONE_FOLLOW.unavailableReasons[availability.reason] : undefined, suggestion, dismissSuggestion };
}
