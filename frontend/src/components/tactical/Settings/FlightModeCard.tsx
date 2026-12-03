"use client";
import React from "react";
import { Bot } from "lucide-react";
import { EVIDENCE_UI, FLIGHT_MODE_UI } from "@/constants/tactical";
import { useFlightMode } from "@/hooks/useFlightMode";
import { EvidenceSectionHeader } from "../IncidentLogs/EvidenceSectionHeader";
import { AutopilotStatusCard, FlightModeSelector } from "../FlightControlDeck/auto";

export const FlightModeCard: React.FC = () => {
  const flight = useFlightMode();
  return (
    <section aria-label={FLIGHT_MODE_UI.title} className={EVIDENCE_UI.cardClass}>
      <EvidenceSectionHeader icon={Bot} title={FLIGHT_MODE_UI.title} description={FLIGHT_MODE_UI.description} />
      <FlightModeSelector value={flight.mode} disabled={flight.pending || flight.isLoading}
        onChange={mode => void flight.changeMode(mode)} />
      {flight.isAuto && flight.status && <AutopilotStatusCard status={flight.status} />}
      {flight.error && <p role="alert" className={FLIGHT_MODE_UI.errorClass}>{flight.error}</p>}
    </section>
  );
};

export default FlightModeCard;
