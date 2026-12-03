import type { ClassificationLegendItem, ViewportLayoutOption } from "@/types";
import { Columns2, LayoutGrid, Square } from "lucide-react";

export const VIEWPORT_LAYOUT_CAPACITY = { single: 1, dual: 2, quad: 4 } as const;

export const VIEWPORT_LAYOUT_OPTIONS: readonly ViewportLayoutOption[] = [
  { mode: "single", label: "Single", tooltip: "Focus on the selected camera", icon: Square, minCameras: 1 },
  { mode: "dual", label: "Split", tooltip: "Show two connected cameras", icon: Columns2, minCameras: 2 },
  { mode: "quad", label: "Grid", tooltip: "Show up to four connected cameras", icon: LayoutGrid, minCameras: 3 },
];

export const CLASSIFICATION_LEGEND_ITEMS: readonly ClassificationLegendItem[] = [
  { label: "Person", dotClass: "bg-emerald-400" },
  { label: "Selected suspect", dotClass: "bg-amber-400" },
] as const;

export const TACTICAL_FEED_PREVIEW_TOKENS = {
  canvasWidth: 320,
  canvasHeight: 180,
  gridSize: 24,
  scanlineSpeed: 1.5,
  cornerBracketLength: 10,
  colors: {
    background: "#030712",
    grid: "rgba(30, 41, 59, 0.4)",
    groundHorizon: "rgba(59, 130, 246, 0.25)",
    groundWireframe: "rgba(71, 85, 105, 0.3)",
    aerialRadar: "rgba(59, 130, 246, 0.25)",
    scanline: "rgba(59, 130, 246, 0.35)",
    brackets: "rgba(148, 163, 184, 0.6)",
    timestamp: "rgba(226, 232, 240, 0.75)",
    targetBox: "#10B981",
    targetLabelBg: "rgba(16, 185, 129, 0.9)",
    targetLabelText: "#000000",
  },
  typography: {
    tagFont: "bold 8px monospace",
    timestampFont: "9px monospace",
  },
  labels: {
    liveAiDetect: "LIVE ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â¢ AI DETECT",
    feedReestablishing: "FEED RE-ESTABLISHING...",
    liveCoverageSuffix: "LIVE COVERAGE",
    defaultFpsResolution: "1080p @ 25 FPS",
  },
} as const;

export const VIEWPORT_CONTROLS = {
  frameClass: "viewport-frame",
  singleGridClass: "grid grid-cols-1",
  gridClass: "grid grid-cols-1 md:grid-cols-2",
  headerClass: "flex shrink-0 flex-wrap items-center justify-between gap-x-4 gap-y-3 border-b border-slate-700/60 bg-slate-950 px-4 py-3",
  identityClass: "flex min-w-0 basis-full items-center gap-2.5 sm:basis-auto sm:flex-1",
  titleClass: "truncate text-xs font-semibold tracking-wide text-slate-100 sm:text-sm",
  iconClass: "size-4 shrink-0",
  sensorIconClass: "size-4 shrink-0 text-blue-300",
  controlsClass: "flex max-w-full flex-wrap items-center gap-2",
  actionGroupClass: "flex min-w-0 max-w-full flex-wrap items-center gap-2",
  responsiveLabelClass: "sr-only sm:not-sr-only",
  buttonClass: "inline-flex min-h-9 items-center justify-center gap-2 rounded-lg border border-slate-700/80 bg-slate-950 px-3 text-xs font-medium text-slate-200 transition-colors hover:bg-slate-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-400 disabled:cursor-not-allowed disabled:opacity-50",
  layoutGroupClass: "inline-flex max-w-full flex-wrap items-center gap-1 rounded-lg border border-slate-700/80 bg-slate-900 p-1",
  layoutButtonClass: "inline-flex min-h-8 items-center gap-1.5 rounded-md px-2.5 text-xs font-medium transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-400",
  activeLayoutClass: "bg-blue-600 text-white shadow-sm",
  inactiveLayoutClass: "text-slate-300 hover:bg-slate-800",
  feedbackClass: "basis-full text-xs text-emerald-200",
  errorClass: "basis-full text-xs text-red-200",
  snapshot: { idle: "Snapshot", pending: "Saving…", success: "Snapshot saved to evidence." },
  fullscreen: { enter: "Fullscreen", exit: "Exit fullscreen", unsupported: "Fullscreen is unavailable in this browser" },
  feedbackDurationMs: 3000,
} as const;
