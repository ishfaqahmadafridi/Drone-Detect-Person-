import React from "react";
import { ArrowLeft, ArrowRight } from "lucide-react";
import type { WizardNavProps, WizardNextButtonProps } from "@/types";
import { GROUND_WIZARD_UI } from "@/constants/tactical";

/** Back (when there is a previous step) on the left, the step's main action on the right. */
export const WizardNav: React.FC<WizardNavProps> = ({ onBack, children }) => (
  <div className={GROUND_WIZARD_UI.navClass[onBack ? "withBack" : "alone"]}>
    {onBack && (
      <button type="button" onClick={onBack} className={GROUND_WIZARD_UI.backButtonClass}>
        <ArrowLeft aria-hidden="true" className={GROUND_WIZARD_UI.navIconClass} />
        <span>{GROUND_WIZARD_UI.back}</span>
      </button>
    )}
    {children}
  </div>
);

export const WizardNextButton: React.FC<WizardNextButtonProps> = ({ label, onClick, disabled = false }) => (
  <button type="button" onClick={onClick} disabled={disabled} className={GROUND_WIZARD_UI.nextButtonClass}>
    <span>{label}</span>
    <ArrowRight aria-hidden="true" className={GROUND_WIZARD_UI.navIconClass} />
  </button>
);
