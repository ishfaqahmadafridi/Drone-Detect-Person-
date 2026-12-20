"use client";
import { TACTICAL_VIEW_STYLES } from "@/constants/tactical";
import { useEscapeKey } from "@/hooks/useEscapeKey";
import { useDetectedTargets } from "@/hooks/useDetectedTargets";
import React from "react";
import type { DetectedPersonsModalProps } from "@/types";
import {
  DetectedPersonCard, DetectedPersonsEmpty, DetectedPersonsFooter, DetectedPersonsHeader, DetectedPersonsMetrics,
} from "./DetectedPersons";

export const DetectedPersonsModal: React.FC<DetectedPersonsModalProps> = ({ isOpen, onClose, viewMode = "aerial" }) => {
  const { detections, selectedTargetIds, manual, toggleTarget, intrudersCount } = useDetectedTargets();
  useEscapeKey(isOpen, onClose);

  if (!isOpen) return null;

  return (
    <div className={TACTICAL_VIEW_STYLES.DetectedPersonsModal_div_className} onClick={onClose}>
      <div className={TACTICAL_VIEW_STYLES.DetectedPersonsModal_div_className_2} onClick={(e) => e.stopPropagation()}>
        <DetectedPersonsHeader isGround={viewMode === "ground"} onClose={onClose} />
        <DetectedPersonsMetrics total={detections.length} intruders={intrudersCount} manual={manual} />
        <div className="flex-1 overflow-y-auto p-6 flex flex-col gap-3 min-h-[220px]">
          {detections.length === 0 ? (
            <DetectedPersonsEmpty />
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {detections.map((target, index) => (
                <DetectedPersonCard key={target.id || index} target={target} index={index} manual={manual}
                  isSelected={selectedTargetIds.includes(target.id)} onToggle={toggleTarget} />
              ))}
            </div>
          )}
        </div>
        <DetectedPersonsFooter onClose={onClose} />
      </div>
    </div>
  );
};

export default DetectedPersonsModal;
