import { TACTICAL_VIEW_STYLES } from "@/constants/tactical";
import { detectionGeometry } from "@/utils/detectionGeometry";
import type { DetectedPersonCardProps } from "@/types";
import { ShieldAlert, ShieldCheck, Crosshair } from "lucide-react";

export function DetectedPersonCard({ target, index, isSelected, manual, onToggle }: DetectedPersonCardProps) {
  const { confPercent, x, y, width, height } = detectionGeometry(target);
  return (
    <div
      className={`p-3.5 rounded-xl border flex flex-col justify-between gap-2.5 transition-all ${
        target.is_intruder
          ? TACTICAL_VIEW_STYLES.DetectedPersonsModal_div_className_7
          : isSelected
          ? TACTICAL_VIEW_STYLES.DetectedPersonsModal_div_className_8
          : TACTICAL_VIEW_STYLES.DetectedPersonsModal_div_className_9
      }`}
    >
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className={TACTICAL_VIEW_STYLES.DetectedPersonsModal_span_className_7}>
            ID #{target.id ?? index + 1}
          </span>
          {target.is_intruder ? (
            <span className={TACTICAL_VIEW_STYLES.DetectedPersonsModal_span_className_8}>
              <ShieldAlert className={TACTICAL_VIEW_STYLES.DetectedPersonsModal_ShieldAlert_className} /> INTRUDER
            </span>
          ) : (
            <span className={TACTICAL_VIEW_STYLES.DetectedPersonsModal_span_className_9}>
              <ShieldCheck className={TACTICAL_VIEW_STYLES.FlightPhysicsGrid_Compass_className} /> SECURE
            </span>
          )}
        </div>
        <span className={TACTICAL_VIEW_STYLES.DetectedPersonsModal_span_className_10}>{confPercent}% CONF</span>
      </div>

      <div className={TACTICAL_VIEW_STYLES.DetectedPersonsModal_div_className_10}>
        <div>
          POS: <span className={TACTICAL_VIEW_STYLES.DetectedPersonsModal_span_className_11}>{x}, {y}</span>
        </div>
        <div className="text-right">
          SIZE: <span className={TACTICAL_VIEW_STYLES.DetectedPersonsModal_span_className_11}>{width}×{height}px</span>
        </div>
        {target.speed_px_s !== undefined && (
          <div className={TACTICAL_VIEW_STYLES.DetectedPersonsModal_div_className_11}>
            VELOCITY:{" "}
            <span className={TACTICAL_VIEW_STYLES.DetectedPersonsModal_span_className_12}>
              {target.speed_px_s.toFixed(1)} px/s
            </span>
          </div>
        )}
      </div>

      {manual && (
        <button
          type="button"
          onClick={() => onToggle(target.id)}
          className={`w-full py-1 px-2 rounded-lg font-mono-code text-xs font-semibold flex items-center justify-center gap-1.5 transition-all ${
            isSelected
              ? TACTICAL_VIEW_STYLES.DetectedPersonsModal_button_className_2
              : TACTICAL_VIEW_STYLES.DetectedPersonsModal_button_className_3
          }`}
        >
          <Crosshair className="w-3.5 h-3.5" />
          {isSelected ? "TARGET LOCKED" : "LOCK TARGET"}
        </button>
      )}
    </div>
  );
}
