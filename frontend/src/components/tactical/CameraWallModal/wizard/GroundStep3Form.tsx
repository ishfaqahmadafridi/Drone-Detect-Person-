"use client";
import React from "react";
import type { GroundStep3FormProps } from "@/types";
import { GROUND_WIZARD_UI } from "@/constants/tactical";
import { groundSensorValidity, isUsbCapture } from "@/utils/groundSensorConfig";
import { GroundPresetPicker } from "./GroundPresetPicker";
import { NetworkCameraFields, UsbDeviceField, WizardNav, WizardNextButton, WizardStepHeader, WizardValidationBanner } from "./parts";

export const GroundStep3Form: React.FC<GroundStep3FormProps> = ({ config, onChangeField, onApplyPreset, onBack, onNext }) => {
  const { valid } = groundSensorValidity(config);
  const Fields = isUsbCapture(config) ? UsbDeviceField : NetworkCameraFields;
  return (
    <div className={GROUND_WIZARD_UI.stepClass}>
      <WizardStepHeader {...GROUND_WIZARD_UI.steps.params} />
      <GroundPresetPicker config={config} onApplyPreset={onApplyPreset} />
      <Fields config={config} onChangeField={onChangeField} />
      <WizardValidationBanner valid={valid} />
      <WizardNav onBack={onBack}>
        <WizardNextButton label={GROUND_WIZARD_UI.next.params} disabled={!valid} onClick={() => { if (valid) onNext(); }} />
      </WizardNav>
    </div>
  );
};

export default GroundStep3Form;
