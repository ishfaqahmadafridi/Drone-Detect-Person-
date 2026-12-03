import React from "react";
import { Crosshair, ShieldAlert, ShieldCheck } from "lucide-react";
import type { PersonCardProps } from "@/types";
import { PERSONS_MODAL_UI } from "@/constants/tactical";
import { personCardTone, personGeometry } from "@/utils/detectedPersons";

export const PersonCard: React.FC<PersonCardProps> = ({ person, selected, onToggleLock, lockPending }) => {
  const ui = PERSONS_MODAL_UI;
  const { x, y, width, height } = personGeometry(person);
  const status = person.is_intruder ? "intruder" : "clear";
  const StatusIcon = person.is_intruder ? ShieldAlert : ShieldCheck;
  return (
    <li className={`${ui.cardClass.base} ${ui.cardClass[personCardTone(person, selected)]}`}>
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className={ui.idClass}>{ui.idPrefix}{person.id}</span>
          <span className={ui.statusBadgeClass[status]}>
            <StatusIcon aria-hidden="true" className={ui.statusIconClass[status]} />
            {person.is_intruder ? ui.intruderLabel : ui.clearLabel}
          </span>
        </div>
        <span className={ui.confidenceClass}>{Math.round(person.conf * 100)}{ui.confidenceSuffix}</span>
      </div>
      <dl className={ui.factsClass}>
        <div><dt className="inline">{ui.positionLabel}: </dt><dd className={`inline ${ui.factValueClass}`}>{x}, {y}</dd></div>
        <div className="text-right"><dt className="inline">{ui.sizeLabel}: </dt><dd className={`inline ${ui.factValueClass}`}>{width}×{height}{ui.sizeUnit}</dd></div>
        {person.speed_px_s !== undefined && (
          <div className={ui.speedRowClass}>
            <dt className="inline">{ui.speedLabel}: </dt>
            <dd className={`inline ${ui.speedValueClass}`}>{person.speed_px_s.toFixed(1)} {ui.speedUnit}</dd>
          </div>
        )}
      </dl>
      {onToggleLock && (
        <button type="button" onClick={onToggleLock} disabled={lockPending} aria-pressed={selected}
          className={`${ui.lockButtonClass.base} ${ui.lockButtonClass[selected ? "on" : "off"]}`}>
          <Crosshair aria-hidden="true" className={ui.lockIconClass} />
          {selected ? ui.lockedLabel : ui.lockLabel}
        </button>
      )}
    </li>
  );
};
