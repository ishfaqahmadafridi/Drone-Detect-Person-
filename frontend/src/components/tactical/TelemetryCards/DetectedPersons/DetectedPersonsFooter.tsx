import { TACTICAL_VIEW_STYLES } from "@/constants/tactical";
import type { DetectedPersonsFooterProps } from "@/types";
import { Eye } from "lucide-react";

export function DetectedPersonsFooter({ onClose }: DetectedPersonsFooterProps) {
  return (
    <div className={TACTICAL_VIEW_STYLES.DetectedPersonsModal_div_className_12}>
      <div className="flex items-center gap-2">
        <Eye className={TACTICAL_VIEW_STYLES.PerimeterNetworkStatus_Network_className} />
        <span>PRESS [ESC] OR CLICK OUTSIDE TO RETURN</span>
      </div>
      <button type="button" onClick={onClose} className={TACTICAL_VIEW_STYLES.DetectedPersonsModal_button_className_4}>
        DISMISS
      </button>
    </div>
  );
}
