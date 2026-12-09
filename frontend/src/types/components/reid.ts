import type { ReIDCandidate, ReIDTarget } from "../reid";

export interface ReIDCandidateCardProps {
  candidate: ReIDCandidate;
  pending: boolean;
  onConfirm: () => void;
}

export interface ReIDTargetResultsProps {
  target: ReIDTarget;
  pending: boolean;
  onConfirm: (trackKey: string) => void;
}
