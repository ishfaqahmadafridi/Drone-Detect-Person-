import React from "react";
import type { PersonsMetricsRibbonProps } from "@/types";
import { PERSONS_MODAL_UI } from "@/constants/tactical";

export const PersonsMetricsRibbon: React.FC<PersonsMetricsRibbonProps> = ({ total, intruders, trackingMode }) => {
  const ui = PERSONS_MODAL_UI;
  return (
    <dl className={ui.ribbonClass}>
      <div className="flex flex-col">
        <dt className={ui.metricLabelClass}>{ui.metrics.total}</dt>
        <dd className={ui.metricValueClass.total}>{total} {ui.totalSuffix}</dd>
      </div>
      <div className="flex flex-col">
        <dt className={ui.metricLabelClass}>{ui.metrics.intruders}</dt>
        <dd className={ui.metricValueClass[intruders > 0 ? "alarm" : "calm"]}>{intruders} {ui.intruderSuffix}</dd>
      </div>
      <div className="flex flex-col">
        <dt className={ui.metricLabelClass}>{ui.metrics.mode}</dt>
        <dd className={ui.metricValueClass.mode}>{ui.modeLabel[trackingMode]}</dd>
      </div>
    </dl>
  );
};
