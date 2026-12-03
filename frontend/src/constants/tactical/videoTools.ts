import { VIDEO_TOOLS_BUTTON_BASE } from "./shared";

/** Ground suspect picker: one card, one way per intent (pick in view, or pause and pick). */
export const SUSPECT_PICKER = {
  cardClass: "flex flex-col gap-4 rounded-xl border border-slate-700/60 bg-white p-5 text-slate-100 shadow-lg",
  peopleLabelClass: "text-xs font-medium text-slate-400",
  peopleRowClass: "flex flex-wrap items-center gap-2",
  personButtonClass: "inline-flex min-h-9 items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-950 px-3 text-sm font-medium text-slate-100 transition-[transform,border-color,background-color] duration-150 [transition-timing-function:var(--ease-out-spring)] hover:border-blue-500 hover:bg-blue-950 active:scale-[0.97] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 disabled:cursor-not-allowed disabled:opacity-50",
  personConfidenceClass: "text-xs font-normal text-slate-400",
  emptyClass: "text-xs text-slate-400",
  footerClass: "flex flex-wrap items-center justify-between gap-3",
  selectedHeaderClass: "flex flex-wrap items-center justify-between gap-3",
  selectedLabelClass: "text-sm font-semibold text-slate-100",
  galleryClass: "flex gap-3 overflow-x-auto pb-1",
  portraitClass: "w-36 shrink-0 space-y-2 rounded-lg border border-slate-800 bg-slate-900 p-2",
  portraitImageClass: "h-32 w-full rounded-md bg-slate-950 object-contain",
  portraitCaptionClass: "text-xs font-medium text-slate-200",
} as const;

export const VIDEO_TOOLS = {
  zoomLevels: [1, 2, 4],
  sectionClass: "flex flex-col divide-y divide-slate-800 border-t border-slate-800 bg-slate-950 text-slate-100",
  viewRowClass: "flex flex-wrap items-center gap-x-6 gap-y-3 px-4 py-3 select-none",
  groupClass: "flex items-center gap-2.5",
  groupLabelClass: "text-xs font-medium text-slate-400",
  segmentedClass: "inline-flex items-center rounded-lg border border-slate-800 bg-slate-900 p-0.5",
  segmentClass: {
    idle: "min-h-8 min-w-10 rounded-md px-2.5 text-xs font-semibold text-slate-400 hover:text-slate-100 focus-visible:outline focus-visible:outline-2 focus-visible:outline-blue-600",
    active: "min-h-8 min-w-10 rounded-md px-2.5 text-xs font-semibold bg-slate-950 text-slate-100 shadow-sm focus-visible:outline focus-visible:outline-2 focus-visible:outline-blue-600",
  },
  switchTrackClass: {
    off: "relative inline-flex h-6 w-11 shrink-0 items-center rounded-full bg-slate-700 transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600",
    on: "relative inline-flex h-6 w-11 shrink-0 items-center rounded-full bg-blue-600 transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600",
  },
  switchThumbClass: {
    off: "inline-block h-5 w-5 translate-x-0.5 rounded-full bg-white shadow transition-transform duration-200 [transition-timing-function:var(--ease-out-spring)]",
    on: "inline-block h-5 w-5 translate-x-[1.375rem] rounded-full bg-white shadow transition-transform duration-200 [transition-timing-function:var(--ease-out-spring)]",
  },
  cardClass: "flex flex-col gap-4 px-4 py-4 sm:flex-row sm:items-center sm:justify-between",
  cardBodyClass: "flex min-w-0 items-start gap-3",
  iconWrapClass: "flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-blue-900 text-blue-600",
  iconClass: "h-5 w-5",
  titleClass: "text-sm font-semibold text-slate-100",
  bodyClass: "mt-0.5 text-xs leading-relaxed text-slate-400",
  actionsClass: "flex flex-wrap items-center gap-2",
  primaryButtonClass: `${VIDEO_TOOLS_BUTTON_BASE} bg-blue-600 text-white hover:bg-blue-700`,
  secondaryButtonClass: `${VIDEO_TOOLS_BUTTON_BASE} border border-slate-700 bg-slate-950 text-slate-200 hover:border-slate-500`,
  statusClass: "text-xs font-medium text-emerald-600",
  errorClass: "text-xs font-medium text-rose-600",
  referenceClass: "flex flex-col gap-4 px-4 py-4",
  uploadFormats: "MP4, MOV, AVI, MKV or WEBM, up to 500 MB",
} as const;

export const VIDEO_TESTING = {
  quickSelectLimit: 6,
  captureAttempts: 5,
  captureRetryMs: 300,
  aerialNavigationDelayMs: 350,
  defaultFrameWidth: 1280,
  defaultFrameHeight: 720,
  minimumCropSize: 10,
  cameraQueryStaleMs: 15000,
  extensions: [".mp4", ".avi", ".mov", ".mkv", ".webm", ".m4v"] as string[],
  maxBytes: 500 * 1024 * 1024,
  uploadTimeoutMs: 10 * 60 * 1000,
  buttonClass: "inline-flex items-center justify-center rounded border border-cyan-700/80 bg-slate-900 px-3 py-1.5 text-xs font-medium text-cyan-200 hover:bg-slate-800 hover:border-cyan-500 whitespace-nowrap cursor-pointer transition-colors disabled:opacity-50 disabled:cursor-not-allowed",
  dialogBackdropClass: "fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-4",
  dialogClass: "w-full max-w-5xl max-h-[95vh] overflow-auto rounded-xl border border-slate-600 bg-slate-950 p-4 space-y-3 text-slate-100",
  boxClass: "absolute border-2 border-cyan-400 bg-transparent hover:bg-cyan-400/20",
  selectedBoxClass: "absolute border-4 border-amber-400 bg-amber-400/20",
  boxLabelClass: "absolute top-0 left-0 whitespace-nowrap bg-slate-950 text-xs text-slate-50 px-1",
} as const;

export const SUSPECT_FREEZE_STYLES = {
  title: "text-lg font-semibold text-slate-100 flex items-center gap-2",
  icon: "w-5 h-5 text-amber-400",
  description: "text-sm text-slate-300",
  counts: "text-xs font-mono-code text-cyan-400",
  frame: "relative w-full rounded-lg overflow-hidden border border-slate-700 shadow-xl",
  image: "absolute inset-0 w-full h-full object-contain bg-black",
  choices: "flex flex-wrap gap-2",
  selectedChoice: "px-2.5 py-1 rounded bg-amber-400 text-slate-950 font-bold text-xs",
  empty: "text-amber-400 text-xs",
  error: "text-rose-400 text-xs",
  actions: "flex flex-wrap gap-2 pt-2 border-t border-slate-800",
  confirm: "px-4 py-2 rounded-md bg-cyan-600 hover:bg-cyan-500 text-white font-bold text-xs font-mono-code shadow-md transition-all disabled:opacity-50",
} as const;
