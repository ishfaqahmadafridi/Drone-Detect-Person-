import { TACTICAL_VIEW_STYLES } from "@/constants/tactical";
import { Users } from "lucide-react";

export function DetectedPersonsEmpty() {
  return (
    <div className="flex flex-col items-center justify-center py-10 text-center gap-3 my-auto">
      <div className={TACTICAL_VIEW_STYLES.DetectedPersonsModal_div_className_6}>
        <Users className={TACTICAL_VIEW_STYLES.DetectedPersonsModal_Radar_className} />
      </div>
      <div className="flex flex-col gap-1 max-w-sm">
        <span className={TACTICAL_VIEW_STYLES.DetectedPersonsModal_span_className_5}>
          SECTOR SECURE — NO ACTIVE PERSONS
        </span>
        <span className={TACTICAL_VIEW_STYLES.DetectedPersonsModal_span_className_6}>
          Computer vision detector is actively polling video feed. New persons will
          appear with track IDs & coordinates automatically.
        </span>
      </div>
    </div>
  );
}
