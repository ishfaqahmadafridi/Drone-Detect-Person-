"use client";
import React from "react";
import type { GroundStep1DeviceProps } from "@/types";
import { GROUND_WIZARD_UI } from "@/constants/tactical";
import { WizardChoiceCard, WizardNav, WizardNextButton, WizardStepHeader } from "./parts";

export const GroundStep1Device: React.FC<GroundStep1DeviceProps> = ({ selectedDevice, onSelectDevice, onNext }) => (
  <div className={GROUND_WIZARD_UI.stepClass}>
    <WizardStepHeader {...GROUND_WIZARD_UI.steps.device} />
    <div className={GROUND_WIZARD_UI.cardGridClass}>
      {GROUND_WIZARD_UI.devices.map(option => (
        <WizardChoiceCard key={option.value} icon={option.icon} title={option.title} description={option.description}
          selected={selectedDevice === option.value} onSelect={() => onSelectDevice(option.value)} />
      ))}
    </div>
    <WizardNav>
      <WizardNextButton label={GROUND_WIZARD_UI.next.device} onClick={onNext} />
    </WizardNav>
  </div>
);

export default GroundStep1Device;
