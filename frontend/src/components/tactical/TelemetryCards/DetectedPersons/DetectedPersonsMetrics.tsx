import { TACTICAL_VIEW_STYLES } from "@/constants/tactical";
import type { DetectedPersonsMetricsProps } from "@/types";

export function DetectedPersonsMetrics({ total, intruders, manual }: DetectedPersonsMetricsProps) {
  return (
    <div className={TACTICAL_VIEW_STYLES.DetectedPersonsModal_div_className_5}>
      <div className="flex flex-col">
        <span className={TACTICAL_VIEW_STYLES.PreviewTelemetryAudit_span_className_4}>TOTAL DETECTIONS</span>
        <span className={TACTICAL_VIEW_STYLES.DetectedPersonsModal_span_className_2}>{total} Persons</span>
      </div>
      <div className="flex flex-col">
        <span className={TACTICAL_VIEW_STYLES.PreviewTelemetryAudit_span_className_4}>PERIMETER INTRUDERS</span>
        <span
          className={`font-bold text-base ${
            intruders > 0 ? TACTICAL_VIEW_STYLES.SidebarTelemetryWidget_Battery_className : TACTICAL_VIEW_STYLES.BatteryHealthGauge_strong_className
          }`}
        >
          {intruders} Breaches
        </span>
      </div>
      <div className="flex flex-col">
        <span className={TACTICAL_VIEW_STYLES.PreviewTelemetryAudit_span_className_4}>TRACKING PROTOCOL</span>
        <span className={TACTICAL_VIEW_STYLES.DetectedPersonsModal_span_className_3}>
          {manual ? "MANUAL LOCK" : "AUTONOMOUS"}
        </span>
      </div>
    </div>
  );
}
