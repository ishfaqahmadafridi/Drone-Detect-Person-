import React from "react";
import type { WallUplinkChoicesProps } from "@/types";
import { GROUND_WIZARD_UI } from "@/constants/tactical";
import { WizardChoiceCard } from "./WizardChoiceCard";
import { WizardSubtypeOption } from "./WizardSubtypeOption";

/** Wired vs wireless, then the interface for the chosen one. */
export const WallUplinkChoices: React.FC<WallUplinkChoicesProps> = ({
  connectionType, wiredSubtype, wirelessSubtype, onChangeConnectionType, onChangeWiredSubtype, onChangeWirelessSubtype,
}) => (
  <div className="flex flex-col gap-3">
    <div className={GROUND_WIZARD_UI.cardGridClass}>
      {GROUND_WIZARD_UI.connections.map(option => (
        <WizardChoiceCard key={option.value} icon={option.icon} title={option.title} description={option.description}
          selected={connectionType === option.value} onSelect={() => onChangeConnectionType(option.value)} />
      ))}
    </div>
    <div role="group" aria-label={GROUND_WIZARD_UI.interfaceLabel} className={GROUND_WIZARD_UI.panelClass}>
      <span className={GROUND_WIZARD_UI.subtitleClass}>{GROUND_WIZARD_UI.interfaceLabel}</span>
      <div className={GROUND_WIZARD_UI.optionGridClass}>
        {connectionType === "wired"
          ? GROUND_WIZARD_UI.wiredSubtypes.map(option => (
            <WizardSubtypeOption key={option.value} icon={option.icon} title={option.title} description={option.description}
              selected={wiredSubtype === option.value} onSelect={() => onChangeWiredSubtype(option.value)} />
          ))
          : GROUND_WIZARD_UI.wirelessSubtypes.map(option => (
            <WizardSubtypeOption key={option.value} icon={option.icon} title={option.title} description={option.description}
              selected={wirelessSubtype === option.value} onSelect={() => onChangeWirelessSubtype(option.value)} />
          ))}
      </div>
    </div>
  </div>
);
