import type { ThreatLevel } from "@/types";

export const QUERY_DEFAULTS = { staleTime: 5000, refetchOnWindowFocus: false, retry: 2 } as const;

export const UI_FEEDBACK = { snapshotMs: 800 } as const;

/** Small inline status icons that replace decorative dots; colour carries the state. */
export const STATUS_ICON = {
  base: "h-3.5 w-3.5 shrink-0",
  ok: "text-emerald-600",
  warn: "text-amber-600",
  danger: "text-red-600",
  info: "text-blue-600",
  muted: "text-slate-500",
} as const;

/** Below this width the sidebar starts collapsed so content keeps usable width. */
export const SIDEBAR_AUTO_COLLAPSE_QUERY = "(max-width: 767px)";

export const THREAT_RIBBON_STYLES: Record<ThreatLevel, string> = {
  INTRUSION: "bg-red-950/30 border-red-500/50 text-red-300",
  MONITORING: "bg-blue-950/30 border-blue-500/40 text-blue-300",
  CLEAR: "bg-emerald-950/30 border-emerald-500/40 text-emerald-300",
  MANUAL: "bg-slate-900/80 border-slate-700 text-slate-300",
};

export const DEFAULT_DETECTION_CONFIDENCE = 0.35;

export const BATTERY_THRESHOLDS = { healthy: 50, warning: 20, critical: 25 } as const;

export const TELEMETRY_DISPLAY = { millisecondsPerSecond: 1000 } as const;

export const BRAND_IDENTITY = {
  name: "DRONE CLOCK",
  tagline: "AERIAL SECURITY",
  markPath: "/brand/aero-guard-mark.svg",
  markSize: 64,
  clusterClass: "flex min-w-0 items-center gap-3 select-none",
  headerMarkClass: "size-9 shrink-0 rounded-[9px] sm:size-10 sm:rounded-[10px]",
  sidebarMarkClass: "size-9 shrink-0 rounded-[9px]",
  wordmarkGroupClass: "flex min-w-0 flex-col gap-0.5",
  wordmarkClass: "whitespace-nowrap text-sm font-bold leading-none tracking-[0.12em] text-slate-100 sm:text-[15px]",
  taglineClass: "text-[8px] font-semibold leading-none tracking-[0.24em] text-slate-400 sm:text-[9px]",
  connectionDividerClass: "ml-1 border-l border-slate-700/80 pl-3 sm:ml-3 sm:pl-4",
  connectionClass: "inline-flex items-center gap-1.5 whitespace-nowrap rounded-full border px-2 py-1 text-[10px] font-semibold leading-none sm:px-2.5 sm:text-[11px]",
  connectionIconClass: "size-3.5 shrink-0",
  connection: {
    live: { label: "Live", description: "Backend telemetry connected", className: "border-emerald-500/20 bg-emerald-950 text-emerald-200" },
    offline: { label: "Offline", description: "Backend telemetry disconnected", className: "border-slate-700/80 bg-slate-900 text-slate-400" },
  },
} as const;

export const COMMAND_VIEW_TITLES = { aerial: "Airspace Command", ground: "Perimeter Command" } as const;
