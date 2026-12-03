import React from "react";
import type { GroundFieldsProps } from "@/types";
import { GROUND_WIZARD_UI } from "@/constants/tactical";
import { groundSensorValidity, wizardInputClass } from "@/utils/groundSensorConfig";
import { WizardField } from "./WizardField";

export const UsbDeviceField: React.FC<GroundFieldsProps> = ({ config, onChangeField }) => {
  const invalid = !groundSensorValidity(config).usb;
  const copy = GROUND_WIZARD_UI.fields.usb;
  return (
    <div className={GROUND_WIZARD_UI.formClass}>
      <WizardField label={copy.label} required invalid={invalid} error={copy.error} wide>
        <input type="text" value={config.usbDeviceIndex} placeholder={copy.placeholder} aria-invalid={invalid}
          onChange={event => onChangeField("usbDeviceIndex", event.target.value)} className={wizardInputClass(invalid)} />
      </WizardField>
    </div>
  );
};
