import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import React from "react";
import { ReIDPanel } from "@/components/tactical/ReIDPanel";

const review = vi.fn();
const choice = { target_key: "ground-uuid", track_key: "aerial-uuid" };
const status = {
  status: "ready", last_inference_ms: null, recording_lock: { ...choice, track_id: 7, lost: true },
  targets: [{ target_key: choice.target_key, ground_track_id: 3, candidates: [
    { track_key: choice.track_key, track_id: 7, rank: 1, similarity: .8, can_lock: true, seen_at: 1, image: "/candidate.jpg" },
  ] }],
};
vi.mock("@/hooks/useReID", () => ({ useReID: () => ({ status, review }) }));
vi.mock("@/hooks/useVideoStreamUrl", () => ({ useVideoStreamUrl: () => "/ground" }));
afterEach(cleanup);
it("requires operator confirmation again after losing a recorded candidate", () => {
  vi.stubGlobal("React", React);
  try {
    render(<ReIDPanel />);
    expect(screen.getByText(/Track lost/)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Confirm and lock ID 7" }));
    expect(review).toHaveBeenCalledWith("confirm", choice);
    fireEvent.click(screen.getByRole("button", { name: "Clear lock" }));
    expect(review).toHaveBeenCalledWith("release", status.recording_lock);
  } finally {
    vi.unstubAllGlobals();
  }
});
