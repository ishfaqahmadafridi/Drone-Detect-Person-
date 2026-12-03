import React from "react";
import { Eye } from "lucide-react";
import type { PersonsModalFooterProps } from "@/types";
import { PERSONS_MODAL_UI } from "@/constants/tactical";

export const PersonsModalFooter: React.FC<PersonsModalFooterProps> = ({ onClose }) => (
  <div className={PERSONS_MODAL_UI.footerClass}>
    <div className="flex items-center gap-2">
      <Eye aria-hidden="true" className={PERSONS_MODAL_UI.footerIconClass} />
      <span>{PERSONS_MODAL_UI.footerHint}</span>
    </div>
    <button type="button" onClick={onClose} className={PERSONS_MODAL_UI.dismissClass}>{PERSONS_MODAL_UI.dismissLabel}</button>
  </div>
);
