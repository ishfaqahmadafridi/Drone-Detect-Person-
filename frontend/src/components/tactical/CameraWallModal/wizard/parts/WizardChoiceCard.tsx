import React from "react";
import { ShieldCheck } from "lucide-react";
import type { WizardChoiceCardProps } from "@/types";
import { GROUND_WIZARD_UI } from "@/constants/tactical";

/** Large selectable card (device type, connection type). */
export const WizardChoiceCard: React.FC<WizardChoiceCardProps> = ({ icon: Icon, title, description, selected, onSelect }) => {
  const state = selected ? "on" : "off";
  return (
    <button type="button" aria-pressed={selected} onClick={onSelect}
      className={`${GROUND_WIZARD_UI.cardClass.base} ${GROUND_WIZARD_UI.cardClass[state]}`}>
      <span className={GROUND_WIZARD_UI.cardTopClass}>
        <span className={GROUND_WIZARD_UI.cardIconClass[state]}><Icon aria-hidden="true" className={GROUND_WIZARD_UI.cardIconSize} /></span>
        {selected && (
          <span className={GROUND_WIZARD_UI.selectedBadgeClass}>
            <ShieldCheck aria-hidden="true" className={GROUND_WIZARD_UI.badgeIconClass} /> {GROUND_WIZARD_UI.selectedLabel}
          </span>
        )}
      </span>
      <span>
        <span className={GROUND_WIZARD_UI.cardTitleClass}>{title}</span>
        <span className={GROUND_WIZARD_UI.cardTextClass}>{description}</span>
      </span>
    </button>
  );
};
