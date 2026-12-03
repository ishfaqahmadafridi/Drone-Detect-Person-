import type { DroneDirectionOption, DronePadLayout } from "@/types";
import { ArrowDown, ArrowDownToLine, ArrowLeft, ArrowRight, ArrowUp, ArrowUpToLine, RotateCcw, RotateCw } from "lucide-react";
import { ERROR_BOX_CLASS, DRONE_BUTTON_BASE } from "./shared";

export const DRONE_MOVEMENT = {
  videoStatusIntervalMs: 2000,
  heartbeatMs: 50,
  socketMaxBufferedBytes: 1024,
  socketMaxPendingInputs: 64,
  requestTimeoutMs: 2000,
  controlTimeoutMs: 45000,
  defaultPower: 100,
  maxPower: 100,
  lowBatteryPercent: 20,
  title: "Tello flight control",

  panelClass: "@container flex flex-col gap-4 text-slate-100",
  headerClass: "flex flex-wrap items-center justify-between gap-2",
  titleClass: "text-sm font-semibold text-slate-100",
  badgeRowClass: "flex flex-wrap gap-1.5",
  badgeClass: "rounded-full border px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wide",
  modeBadgeClass: {
    simulation: "border-slate-600 bg-slate-900 text-slate-300",
    tello: "border-cyan-600 bg-cyan-950 text-cyan-200",
  },
  flightBadgeClass: {
    landed: "border-emerald-600 bg-emerald-950 text-emerald-200",
    airborne: "border-sky-500 bg-sky-950 text-sky-200",
    unknown: "border-amber-500 bg-amber-950 text-amber-200",
  },
  flightLabel: { landed: "Landed", airborne: "Airborne", unknown: "State unknown" },
  messageClass: "text-xs leading-relaxed text-slate-300",
  mutedClass: "text-xs text-slate-400",
  errorClass: ERROR_BOX_CLASS,
  sectionLabelClass: "text-[11px] font-semibold uppercase tracking-wider text-slate-400",
  telemetryGridClass: "grid grid-cols-4 gap-2",
  telemetryTileClass: "min-w-0 rounded-lg border border-slate-800 bg-slate-900 px-1.5 py-1.5",
  telemetryLabelClass: "text-[10px] uppercase tracking-wide text-slate-400",
  telemetryValueClass: { normal: "whitespace-nowrap font-mono text-xs font-bold text-slate-100", warn: "whitespace-nowrap font-mono text-xs font-bold text-amber-300" },
  actionGridClass: "grid grid-cols-2 gap-2",
  primaryButtonClass: `${DRONE_BUTTON_BASE} col-span-2 border-blue-600 bg-blue-600 px-3 py-3 text-sm text-white hover:bg-blue-500`,
  buttonClass: `${DRONE_BUTTON_BASE} border-slate-600 bg-slate-900 px-3 py-2.5 text-slate-100 hover:border-slate-400`,
  // Pads need ~292px side by side; stack them rather than shrink below 44px touch targets.
  padsClass: "grid grid-cols-1 justify-items-center gap-3 @min-[18.5rem]:grid-cols-2",
  padClass: "flex flex-col items-center gap-1.5",
  padGridClass: "grid grid-cols-[repeat(3,2.75rem)] grid-rows-[repeat(3,2.75rem)] gap-1",
  directionButtonClass: `${DRONE_BUTTON_BASE} flex h-11 w-11 flex-col items-center justify-center`,
  // Mutually exclusive so Tailwind's CSS order can never let idle colours override the held state.
  directionStateClass: {
    idle: "border-cyan-800 bg-slate-900 text-cyan-100 hover:border-cyan-500",
    active: "border-amber-400 bg-amber-900 text-amber-50 ring-2 ring-amber-400/60",
  },
  directionIconClass: "h-5 w-5",
  emergencyClass: `${DRONE_BUTTON_BASE} w-full border-2 border-red-700 bg-red-600 px-3 py-2.5 text-sm font-bold text-white hover:bg-red-500 focus-visible:outline-red-400`,
  emergencyLabel: "EMERGENCY — stop motors",
  emergencyConfirm: "Stop all motors now? The drone will fall if it is airborne. Use only to prevent injury or damage.",
  cameraRowClass: "flex flex-col items-stretch gap-2",
  hint: "Hold to move, release to stop. Keyboard: WASD moves, arrow keys climb, descend and rotate.",
} as const;

/** `key` is KeyboardEvent.code; `keyLabel` appears in the button tooltip. */
export const DRONE_DIRECTIONS: readonly DroneDirectionOption[] = [
  { direction: "forward", label: "Forward", axis: "forward_back", sign: 1, key: "KeyW", keyLabel: "W", icon: ArrowUp },
  { direction: "backward", label: "Backward", axis: "forward_back", sign: -1, key: "KeyS", keyLabel: "S", icon: ArrowDown },
  { direction: "left", label: "Left", axis: "left_right", sign: -1, key: "KeyA", keyLabel: "A", icon: ArrowLeft },
  { direction: "right", label: "Right", axis: "left_right", sign: 1, key: "KeyD", keyLabel: "D", icon: ArrowRight },
  { direction: "up", label: "Up", axis: "up_down", sign: 1, key: "ArrowUp", keyLabel: "Arrow up", icon: ArrowUpToLine },
  { direction: "down", label: "Down", axis: "up_down", sign: -1, key: "ArrowDown", keyLabel: "Arrow down", icon: ArrowDownToLine },
  { direction: "rotateLeft", label: "Rotate left", axis: "yaw", sign: -1, key: "ArrowLeft", keyLabel: "Arrow left", icon: RotateCcw },
  { direction: "rotateRight", label: "Rotate right", axis: "yaw", sign: 1, key: "ArrowRight", keyLabel: "Arrow right", icon: RotateCw },
];

/** Two gamepad-style pads; null cells are empty. Movement sits under the left hand (WASD). */
export const DRONE_PADS: readonly DronePadLayout[] = [
  { label: "Move", cells: [null, "forward", null, "left", null, "right", null, "backward", null] },
  { label: "Altitude & turn", cells: [null, "up", null, "rotateLeft", null, "rotateRight", null, "down", null] },
];
