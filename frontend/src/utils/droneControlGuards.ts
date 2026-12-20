import type { DroneControlRefs } from "@/types";

/** A connect, action, camera start or follow change is already running. */
export function controlBusy(refs: DroneControlRefs) {
  return refs.busy.current || refs.cameraBusy.current || refs.emergencyBusy.current;
}

/** The operator is looking at this page; a hidden or blurred tab must never keep commanding the drone. */
export function inForeground(refs: DroneControlRefs) {
  return refs.focused.current && !document.hidden;
}
