import React from "react";
import { LoaderCircle, Zap } from "lucide-react";
import type { WizardConnectButtonProps } from "@/types";
import { GROUND_WIZARD_UI } from "@/constants/tactical";

export const WizardConnectButton: React.FC<WizardConnectButtonProps> = ({ isConnecting, onConnect }) => {
  const Icon = isConnecting ? LoaderCircle : Zap;
  return (
    <button type="button" onClick={onConnect} disabled={isConnecting} aria-busy={isConnecting}
      className={GROUND_WIZARD_UI.connectButtonClass}>
      <Icon aria-hidden="true" className={GROUND_WIZARD_UI.connectIconClass[isConnecting ? "busy" : "idle"]} />
      <span>{isConnecting ? GROUND_WIZARD_UI.connecting : GROUND_WIZARD_UI.connect}</span>
    </button>
  );
};
