import React from "react";
import type { GroundReviewSummaryProps } from "@/types";
import { GROUND_WIZARD_UI } from "@/constants/tactical";
import { groundReviewMedium } from "@/utils/groundSensorConfig";

export const GroundReviewSummary: React.FC<GroundReviewSummaryProps> = ({ config, constructedUrl }) => {
  const { review } = GROUND_WIZARD_UI;
  return (
    <dl className={GROUND_WIZARD_UI.reviewClass}>
      <div className={GROUND_WIZARD_UI.reviewRowClass}>
        <dt className={GROUND_WIZARD_UI.reviewTermClass}>{review.profile}</dt>
        <dd className={GROUND_WIZARD_UI.reviewValueClass}>{review.profiles[config.deviceCategory]}</dd>
      </div>
      <div className={GROUND_WIZARD_UI.reviewRowClass}>
        <dt className={GROUND_WIZARD_UI.reviewTermClass}>{review.medium}</dt>
        <dd className={GROUND_WIZARD_UI.reviewAccentClass}>{groundReviewMedium(config)}</dd>
      </div>
      <div className={GROUND_WIZARD_UI.reviewTargetClass}>
        <dt className={GROUND_WIZARD_UI.reviewTermClass}>{review.target}</dt>
        <dd className={GROUND_WIZARD_UI.reviewUrlClass}>{constructedUrl || review.urlPlaceholder}</dd>
      </div>
    </dl>
  );
};
