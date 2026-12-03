import React from "react";
import type { AutopilotStatusCardProps } from "@/types";
import { FLIGHT_MODE_UI } from "@/constants/tactical";
import { formatMatchScore } from "@/utils/autopilot";
import { AutopilotChecklist } from "./AutopilotChecklist";

/** What Auto mode is doing right now, in plain words, plus the checks it is waiting on. */
export const AutopilotStatusCard: React.FC<AutopilotStatusCardProps> = ({ status }) => {
  const tone = FLIGHT_MODE_UI.phaseTone[status.phase];
  return (
    <section aria-label={FLIGHT_MODE_UI.statusLabel} className={FLIGHT_MODE_UI.cardClass}>
      <div className={FLIGHT_MODE_UI.phaseRowClass}>
        <p role="status" aria-live="polite" className={FLIGHT_MODE_UI.phaseClass}>{FLIGHT_MODE_UI.phaseLabels[status.phase]}</p>
        <span className={FLIGHT_MODE_UI.toneClass[tone]}>{FLIGHT_MODE_UI.toneLabel[tone]}</span>
      </div>
      {status.message && <p className={FLIGHT_MODE_UI.messageClass}>{status.message}</p>}
      {status.ground_target_id !== null && (
        <dl className={FLIGHT_MODE_UI.factsClass}>
          <div><dt className={FLIGHT_MODE_UI.factTermClass}>{FLIGHT_MODE_UI.wallPersonLabel}</dt><dd>#{status.ground_target_id}</dd></div>
          {status.locked_track_id !== null && (
            <div><dt className={FLIGHT_MODE_UI.factTermClass}>{FLIGHT_MODE_UI.dronePersonLabel}</dt><dd>#{status.locked_track_id}</dd></div>
          )}
          {status.similarity !== null && (
            <div><dt className={FLIGHT_MODE_UI.factTermClass}>{FLIGHT_MODE_UI.scoreLabel}</dt><dd>{formatMatchScore(status.similarity)}</dd></div>
          )}
        </dl>
      )}
      {status.checks.length > 0 && <AutopilotChecklist checks={status.checks} />}
      {status.log_file && (
        <p className={FLIGHT_MODE_UI.messageClass}>
          {FLIGHT_MODE_UI.logLabel}: <code>{status.log_file}</code>
          <span className={`block ${FLIGHT_MODE_UI.checkHintClass}`}>{FLIGHT_MODE_UI.logHint}</span>
        </p>
      )}
    </section>
  );
};

export default AutopilotStatusCard;
