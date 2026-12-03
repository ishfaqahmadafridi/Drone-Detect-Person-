import React from "react";
import { Radio, Users, X } from "lucide-react";
import type { PersonsModalHeaderProps } from "@/types";
import { PERSONS_MODAL_UI } from "@/constants/tactical";

export const PersonsModalHeader: React.FC<PersonsModalHeaderProps> = ({ viewMode, onClose }) => (
  <div className={PERSONS_MODAL_UI.headerClass}>
    <div className="flex items-center gap-3">
      <div className={PERSONS_MODAL_UI.headerIconClass}><Users aria-hidden="true" className={PERSONS_MODAL_UI.iconSize} /></div>
      <div>
        <div className="flex items-center gap-2">
          <h3 id="persons-modal-title" className={PERSONS_MODAL_UI.titleClass}>{PERSONS_MODAL_UI.title}</h3>
          <span className={PERSONS_MODAL_UI.sourceBadgeClass}>
            <Radio aria-hidden="true" className={PERSONS_MODAL_UI.sourceIconClass} />
            {PERSONS_MODAL_UI.sourceLabel[viewMode]}
          </span>
        </div>
        <p className={PERSONS_MODAL_UI.subtitleClass}>{PERSONS_MODAL_UI.subtitle}</p>
      </div>
    </div>
    <button type="button" onClick={onClose} className={PERSONS_MODAL_UI.iconButtonClass} aria-label={PERSONS_MODAL_UI.closeLabel}>
      <X aria-hidden="true" className={PERSONS_MODAL_UI.iconSize} />
    </button>
  </div>
);
