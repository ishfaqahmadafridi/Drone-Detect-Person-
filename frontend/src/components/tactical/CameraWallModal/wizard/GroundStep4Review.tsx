"use client";
import React from "react";
import { ShieldCheck } from "lucide-react";
import type { GroundStep4ReviewProps } from "@/types";
import { GROUND_WIZARD_UI } from "@/constants/tactical";
import { StreamLinkProber } from "./StreamLinkProber";
import { GroundReviewSummary, WizardConnectButton, WizardNav, WizardStepHeader } from "./parts";

export const GroundStep4Review: React.FC<GroundStep4ReviewProps> = ({ config, constructedUrl, onConnect, onBack, isConnecting = false }) => (
  <div className={GROUND_WIZARD_UI.stepClass}>
    <WizardStepHeader {...GROUND_WIZARD_UI.steps.review} />
    <GroundReviewSummary config={config} constructedUrl={constructedUrl} />
    <StreamLinkProber
      constructedUrl={constructedUrl}
      sourceType={config.deviceCategory === "mobile_phone" ? "http" : "rtsp"}
      host={config.host}
      port={config.port}
      streamPath={config.streamPath}
      username={config.username}
      password={config.password}
    />
    <WizardNav onBack={onBack}>
      <WizardConnectButton isConnecting={isConnecting} onConnect={onConnect} />
    </WizardNav>
    <p className={GROUND_WIZARD_UI.noteClass}>
      <ShieldCheck aria-hidden="true" className={GROUND_WIZARD_UI.noteIconClass} />
      <span>{GROUND_WIZARD_UI.review.fallbackNote}</span>
    </p>
  </div>
);

export default GroundStep4Review;
