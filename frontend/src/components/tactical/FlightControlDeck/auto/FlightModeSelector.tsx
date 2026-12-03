import React from "react";
import type { FlightModeSelectorProps } from "@/types";
import { FLIGHT_MODE_UI } from "@/constants/tactical";

/** Two toggle buttons (aria-pressed). */
export const FlightModeSelector: React.FC<FlightModeSelectorProps> = ({ value, disabled, onChange }) => (
  <div role="group" aria-label={FLIGHT_MODE_UI.title} className={FLIGHT_MODE_UI.groupClass}>
    {FLIGHT_MODE_UI.options.map(({ mode, label, description, icon: Icon }) => (
      <button key={mode} type="button" aria-pressed={value === mode} disabled={disabled}
        onClick={() => onChange(mode)} className={FLIGHT_MODE_UI.optionClass}>
        <Icon aria-hidden="true" className={FLIGHT_MODE_UI.optionIconClass} />
        <span>
          <span className={FLIGHT_MODE_UI.optionLabelClass}>{label}</span>
          <span className={FLIGHT_MODE_UI.optionTextClass}>{description}</span>
        </span>
      </button>
    ))}
  </div>
);

export default FlightModeSelector;
