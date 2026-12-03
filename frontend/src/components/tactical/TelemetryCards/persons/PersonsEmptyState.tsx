import React from "react";
import { Users } from "lucide-react";
import { PERSONS_MODAL_UI } from "@/constants/tactical";

export const PersonsEmptyState: React.FC = () => (
  <div className={PERSONS_MODAL_UI.emptyClass}>
    <div className={PERSONS_MODAL_UI.emptyIconWrapClass}><Users aria-hidden="true" className={PERSONS_MODAL_UI.emptyIconClass} /></div>
    <p className={PERSONS_MODAL_UI.emptyTitleClass}>{PERSONS_MODAL_UI.emptyTitle}</p>
    <p className={PERSONS_MODAL_UI.emptyTextClass}>{PERSONS_MODAL_UI.emptyText}</p>
  </div>
);
