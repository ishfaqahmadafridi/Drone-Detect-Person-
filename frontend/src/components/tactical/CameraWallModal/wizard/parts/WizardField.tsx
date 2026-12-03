import React from "react";
import type { WizardFieldProps } from "@/types";
import { GROUND_WIZARD_UI } from "@/constants/tactical";

/** Label + input slot + validation text. The input is passed as `children`. */
export const WizardField: React.FC<WizardFieldProps> = ({ label, icon: Icon, required, invalid, invalidTag, error, wide, children }) => (
  <label className={GROUND_WIZARD_UI.fieldClass[wide ? "wide" : "normal"]}>
    <span className={GROUND_WIZARD_UI.fieldLabelClass}>
      <span className={GROUND_WIZARD_UI.fieldNameClass}>
        {Icon && <Icon aria-hidden="true" className={GROUND_WIZARD_UI.fieldIconClass} />}
        <span>{label}</span>
        {required && <span aria-hidden="true" className={GROUND_WIZARD_UI.requiredClass}>*</span>}
      </span>
      {invalid && invalidTag && <span className={GROUND_WIZARD_UI.invalidTagClass}>{invalidTag}</span>}
    </span>
    {children}
    {invalid && error && <span role="alert" className={GROUND_WIZARD_UI.fieldErrorClass}>{error}</span>}
  </label>
);
