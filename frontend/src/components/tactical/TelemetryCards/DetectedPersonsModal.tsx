"use client";
import React from "react";
import type { DetectedPersonsModalProps } from "@/types";
import { PERSONS_MODAL_UI } from "@/constants/tactical";
import { useEscapeKey } from "@/hooks/useEscapeKey";
import { useDetectedPersons } from "@/hooks/useDetectedPersons";
import { PersonCard, PersonsEmptyState, PersonsMetricsRibbon, PersonsModalFooter, PersonsModalHeader } from "./persons";

export const DetectedPersonsModal: React.FC<DetectedPersonsModalProps> = ({ isOpen, onClose, viewMode = "aerial" }) => {
  const persons = useDetectedPersons(viewMode);
  useEscapeKey(isOpen, onClose);
  if (!isOpen) return null;

  return (
    <div className={PERSONS_MODAL_UI.backdropClass} onClick={onClose}>
      <div role="dialog" aria-modal="true" aria-labelledby="persons-modal-title"
        className={PERSONS_MODAL_UI.dialogClass} onClick={event => event.stopPropagation()}>
        <PersonsModalHeader viewMode={viewMode} onClose={onClose} />
        <PersonsMetricsRibbon total={persons.people.length} intruders={persons.intruders} trackingMode={persons.trackingMode} />
        <div className={PERSONS_MODAL_UI.listAreaClass}>
          {persons.error && <p role="alert" className={PERSONS_MODAL_UI.errorClass}>{persons.error}</p>}
          {persons.people.length === 0 ? <PersonsEmptyState /> : (
            <ul className={PERSONS_MODAL_UI.listClass}>
              {persons.people.map(person => (
                <PersonCard key={person.id} person={person} selected={persons.selectedIds.includes(person.id)}
                  lockPending={persons.pendingId !== null}
                  onToggleLock={persons.canLock ? () => void persons.toggleLock(person.id) : undefined} />
              ))}
            </ul>
          )}
        </div>
        <PersonsModalFooter onClose={onClose} />
      </div>
    </div>
  );
};

export default DetectedPersonsModal;
