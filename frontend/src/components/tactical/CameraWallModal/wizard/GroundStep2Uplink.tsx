"use client";
import React from "react";
import type { GroundStep2UplinkProps } from "@/types";
import { GROUND_WIZARD_UI } from "@/constants/tactical";
import { MobileProtocolInfo, WallUplinkChoices, WizardNav, WizardNextButton, WizardStepHeader } from "./parts";

export const GroundStep2Uplink: React.FC<GroundStep2UplinkProps> = ({ deviceCategory, onBack, onNext, ...uplink }) => (
  <div className={GROUND_WIZARD_UI.stepClass}>
    <WizardStepHeader {...GROUND_WIZARD_UI.steps.uplink} />
    {deviceCategory === "wall_cctv" ? <WallUplinkChoices {...uplink} /> : <MobileProtocolInfo />}
    <WizardNav onBack={onBack}>
      <WizardNextButton label={GROUND_WIZARD_UI.next.uplink} onClick={onNext} />
    </WizardNav>
  </div>
);

export default GroundStep2Uplink;
