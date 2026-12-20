import { TACTICAL_VIEW_STYLES } from "@/constants/tactical";
import type { DetectedPersonsHeaderProps } from "@/types";
import { Users, X, Radio } from "lucide-react";

export function DetectedPersonsHeader({ isGround, onClose }: DetectedPersonsHeaderProps) {
  return (
    <div className={TACTICAL_VIEW_STYLES.DetectedPersonsModal_div_className_3}>
      <div className="flex items-center gap-3">
        <div className={TACTICAL_VIEW_STYLES.DetectedPersonsModal_div_className_4}>
          <Users className="w-5 h-5" />
        </div>
        <div>
          <div className="flex items-center gap-2">
            <h3 className={TACTICAL_VIEW_STYLES.DetectedPersonsModal_h3_className}>
              LIVE DETECTED PERSONS & TARGETS
            </h3>
            <span className={TACTICAL_VIEW_STYLES.DetectedPersonsModal_span_className}>
              <Radio className={TACTICAL_VIEW_STYLES.SidebarHeader_Radio_className} />
              {isGround ? "PERIMETER CCTV" : "AERIAL UAV"}
            </span>
          </div>
          <p className={TACTICAL_VIEW_STYLES.DetectedPersonsModal_p_className}>
            Real-time computer vision tracker telemetry & target identification
          </p>
        </div>
      </div>

      <button type="button" onClick={onClose} className={TACTICAL_VIEW_STYLES.DetectedPersonsModal_button_className} aria-label="Close dialog">
        <X className="w-5 h-5" />
      </button>
    </div>
  );
}
