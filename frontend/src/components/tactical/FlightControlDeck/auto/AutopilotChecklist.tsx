import React from "react";
import { CircleCheck, CircleX } from "lucide-react";
import type { AutopilotChecklistProps } from "@/types";
import { FLIGHT_MODE_UI, STATUS_ICON } from "@/constants/tactical";

export const AutopilotChecklist: React.FC<AutopilotChecklistProps> = ({ checks }) => (
  <ul aria-label={FLIGHT_MODE_UI.checklistLabel} className={FLIGHT_MODE_UI.checklistClass}>
    {checks.map(({ key, ok }) => {
      const copy = FLIGHT_MODE_UI.checks[key];
      const Icon = ok ? CircleCheck : CircleX;
      return (
        <li key={key} className={FLIGHT_MODE_UI.checkRowClass}>
          <Icon aria-hidden="true" className={`${STATUS_ICON.base} ${ok ? STATUS_ICON.ok : STATUS_ICON.danger}`} />
          <span>
            <span className={FLIGHT_MODE_UI.checkLabelClass}>{copy.label}</span>
            <span className="sr-only">{ok ? ": ready" : ": not ready"}</span>
            {!ok && <span className={`block ${FLIGHT_MODE_UI.checkHintClass}`}>{copy.hint}</span>}
          </span>
        </li>
      );
    })}
  </ul>
);

export default AutopilotChecklist;
