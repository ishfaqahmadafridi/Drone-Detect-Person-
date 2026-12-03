/** Settings page: only settings the backend or browser actually applies. */
export const SETTINGS_UI = {
  channels: [
    { channel: "aerial", label: "Aerial drone" },
    { channel: "ground", label: "Ground CCTV" },
  ],
  confidence: { min: 0.1, max: 0.9, step: 0.05 },
  /** Normalised centre-of-frame rectangle (x, y in 0–1) used as a quick restricted zone. */
  centreZone: [[0.3, 0.35], [0.7, 0.35], [0.7, 0.85], [0.3, 0.85]] as [number, number][],
  savedMessageMs: 2500,
  cooldownOptions: [
    { seconds: 3, label: "3 seconds" },
    { seconds: 10, label: "10 seconds" },
    { seconds: 30, label: "30 seconds" },
    { seconds: 60, label: "1 minute" },
    { seconds: 300, label: "5 minutes" },
  ],
  cleanupOptions: [
    { days: 7, label: "7 days" },
    { days: 30, label: "30 days" },
    { days: 90, label: "90 days" },
  ],
  selectClass: "min-h-10 rounded-lg border border-slate-700 bg-white px-3 text-sm text-slate-100 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-blue-600 disabled:opacity-50",
  dangerButtonClass: "inline-flex min-h-10 items-center justify-center gap-2 rounded-lg border border-rose-600 bg-white px-3.5 py-2 text-sm font-medium whitespace-nowrap text-rose-600 hover:bg-rose-950 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-rose-600 disabled:cursor-not-allowed disabled:opacity-50",
  channelClass: "flex flex-col gap-3 rounded-lg border border-slate-800 p-4",
  channelHeaderClass: "flex flex-wrap items-baseline justify-between gap-2",
  channelTitleClass: "text-sm font-semibold text-slate-100",
  channelMetaClass: "text-xs text-slate-400",
  sliderRowClass: "flex flex-wrap items-center gap-3",
  sliderLabelClass: "text-xs font-medium text-slate-400",
  sliderClass: "h-2 min-w-[10rem] flex-1 cursor-pointer",
  sliderValueClass: "w-12 text-right text-sm font-semibold text-slate-100 tabular-nums",
  zoneRowClass: "flex flex-wrap items-center justify-between gap-3 border-t border-slate-800 pt-3",
  settingRowClass: "flex flex-wrap items-center justify-between gap-3 py-1",
  settingTextClass: "min-w-0 flex-1",
} as const;
