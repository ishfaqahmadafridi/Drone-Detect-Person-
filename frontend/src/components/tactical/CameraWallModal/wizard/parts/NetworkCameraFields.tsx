import React from "react";
import { Lock, Network } from "lucide-react";
import type { GroundFieldsProps, GroundSensorConfigState } from "@/types";
import { GROUND_WIZARD_UI } from "@/constants/tactical";
import { groundPlaceholderKey, groundSensorValidity, wizardInputClass } from "@/utils/groundSensorConfig";
import { WizardField } from "./WizardField";

/** Host, port, stream path, transport and credentials for an IP camera or phone. */
export const NetworkCameraFields: React.FC<GroundFieldsProps> = ({ config, onChangeField }) => {
  const validity = groundSensorValidity(config);
  const kind = groundPlaceholderKey(config);
  const { fields, portRange } = GROUND_WIZARD_UI;
  return (
    <div className={GROUND_WIZARD_UI.formClass}>
      <WizardField label={fields.host.label} icon={Network} required wide invalid={!validity.host}
        invalidTag={fields.host.tag} error={fields.host.error}>
        <input type="text" value={config.host} placeholder={fields.host.placeholder[kind]} aria-invalid={!validity.host}
          onChange={event => onChangeField("host", event.target.value)} className={wizardInputClass(!validity.host)} />
      </WizardField>
      <WizardField label={fields.port.label} required invalid={!validity.port} invalidTag={fields.port.tag} error={fields.port.error}>
        <input type="number" min={portRange.min} max={portRange.max} value={config.port} placeholder={fields.port.placeholder[kind]}
          aria-invalid={!validity.port} className={wizardInputClass(!validity.port)}
          onChange={event => onChangeField("port", event.target.value === "" ? 0 : Number(event.target.value))} />
      </WizardField>
      <WizardField label={fields.path.label} required wide invalid={!validity.streamPath}
        invalidTag={fields.path.tag} error={fields.path.error}>
        <input type="text" value={config.streamPath} placeholder={fields.path.placeholder[kind]} aria-invalid={!validity.streamPath}
          onChange={event => onChangeField("streamPath", event.target.value)} className={wizardInputClass(!validity.streamPath)} />
      </WizardField>
      <WizardField label={fields.transport.label}>
        <select value={config.transportProtocol} className={wizardInputClass()}
          onChange={event => onChangeField("transportProtocol", event.target.value as GroundSensorConfigState["transportProtocol"])}>
          {fields.transport.options.map(option => <option key={option.value} value={option.value}>{option.label}</option>)}
        </select>
      </WizardField>
      <WizardField label={fields.username.label} icon={Lock}>
        <input type="text" value={config.username} placeholder={fields.username.placeholder} autoComplete="username"
          onChange={event => onChangeField("username", event.target.value)} className={wizardInputClass()} />
      </WizardField>
      <WizardField label={fields.password.label} wide>
        <input type="password" value={config.password} placeholder={fields.password.placeholder} autoComplete="current-password"
          onChange={event => onChangeField("password", event.target.value)} className={wizardInputClass()} />
      </WizardField>
    </div>
  );
};
