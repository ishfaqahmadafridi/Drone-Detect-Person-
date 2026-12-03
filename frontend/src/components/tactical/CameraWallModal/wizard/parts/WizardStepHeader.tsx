import React from "react";
import type { WizardStepHeaderProps } from "@/types";
import { GROUND_WIZARD_UI } from "@/constants/tactical";

export const WizardStepHeader: React.FC<WizardStepHeaderProps> = ({ title, subtitle }) => (
  <div className={GROUND_WIZARD_UI.headerClass}>
    <h3 className={GROUND_WIZARD_UI.titleClass}>{title}</h3>
    <p className={GROUND_WIZARD_UI.subtitleClass}>{subtitle}</p>
  </div>
);
