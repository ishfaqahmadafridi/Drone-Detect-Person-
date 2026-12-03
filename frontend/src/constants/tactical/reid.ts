export const REID_UI = {
  panelClass: "rounded-xl border border-slate-700 bg-slate-950 p-4 text-slate-200 space-y-4",
  mutedClass: "text-sm text-slate-400",
  errorClass: "text-sm text-amber-300",
  cardClass: "rounded-lg border border-slate-700 bg-slate-900 p-3 space-y-2",
  portraitClass: "h-40 w-20 object-contain rounded bg-slate-950",
  stateLabels: {
    collecting: "Collecting clear ground frames",
    searching: "Waiting for complete aerial tracks and matching results",
    candidates: "Possible aerial matches — review visually",
    no_match: "No candidate meets the configured similarity threshold",
  },
} as const;
