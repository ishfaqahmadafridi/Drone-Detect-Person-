import React from "react";
import { GROUND_WIZARD_UI } from "@/constants/tactical";

/** Phones need no interface choice; this lists the streaming apps that work. */
export const MobileProtocolInfo: React.FC = () => (
  <div className={GROUND_WIZARD_UI.panelClass}>
    <span className={GROUND_WIZARD_UI.subtitleClass}>{GROUND_WIZARD_UI.mobileProtocolLabel}</span>
    <ul className={GROUND_WIZARD_UI.optionGridClass}>
      {GROUND_WIZARD_UI.mobileProtocols.map(app => (
        <li key={app.title} className={GROUND_WIZARD_UI.infoClass}>
          <span className={GROUND_WIZARD_UI.infoTitleClass}>{app.title}</span>
          <span className={GROUND_WIZARD_UI.infoTextClass}>{app.description}</span>
        </li>
      ))}
    </ul>
  </div>
);
