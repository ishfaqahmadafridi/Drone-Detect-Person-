import { useRef } from "react";
import type { DroneMovementSocket } from "@/services/api/droneMovementSocket";
import type { DroneControlRefs, DroneDirection } from "@/types";

export function useDroneControlRefs(): DroneControlRefs {
  return {
    session: useRef(""),
    sequence: useRef(0),
    directions: useRef(new Set<DroneDirection>()),
    enabled: useRef(false),
    mounted: useRef(true),
    inFlight: useRef<Promise<void> | null>(null),
    dirty: useRef(false),
    busy: useRef(false),
    focused: useRef(true),
    revision: useRef(0),
    owns: useRef(false),
    cameraBusy: useRef(false),
    emergencyBusy: useRef(false),
    movementSocket: useRef<DroneMovementSocket | null>(null),
    followHeartbeat: useRef(false),
  };
}
