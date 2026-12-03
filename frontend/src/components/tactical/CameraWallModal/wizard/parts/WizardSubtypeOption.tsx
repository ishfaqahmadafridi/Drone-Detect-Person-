import React from "react";
import type { WizardSubtypeOptionProps } from "@/types";
import { GROUND_WIZARD_UI } from "@/constants/tactical";

/** Compact selectable row (interface type). */
export const WizardSubtypeOption: React.FC<WizardSubtypeOptionProps> = ({ icon: Icon, title, description, selected, onSelect }) => (
  <button type="button" aria-pressed={selected} onClick={onSelect}
    className={`${GROUND_WIZARD_UI.optionClass.base} ${GROUND_WIZARD_UI.optionClass[selected ? "on" : "off"]}`}>
    <Icon aria-hidden="true" className={GROUND_WIZARD_UI.optionIconClass} />
    <span className="flex flex-col">
      <span className={GROUND_WIZARD_UI.optionTitleClass}>{title}</span>
      <span className={GROUND_WIZARD_UI.optionTextClass}>{description}</span>
    </span>
  </button>
);
