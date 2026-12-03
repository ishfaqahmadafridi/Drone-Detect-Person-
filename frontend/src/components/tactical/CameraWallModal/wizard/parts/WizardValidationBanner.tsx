import React from "react";
import { CircleCheck, TriangleAlert } from "lucide-react";
import type { WizardValidationBannerProps } from "@/types";
import { GROUND_WIZARD_UI } from "@/constants/tactical";

export const WizardValidationBanner: React.FC<WizardValidationBannerProps> = ({ valid }) => {
  const state = valid ? "valid" : "invalid";
  const Icon = valid ? CircleCheck : TriangleAlert;
  return (
    <div role="status" className={GROUND_WIZARD_UI.bannerClass[state]}>
      <Icon aria-hidden="true" className={GROUND_WIZARD_UI.bannerIconClass[state]} />
      <span>{valid ? GROUND_WIZARD_UI.validBanner : GROUND_WIZARD_UI.invalidBanner}</span>
    </div>
  );
};
