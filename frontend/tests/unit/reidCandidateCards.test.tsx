import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { Provider } from "react-redux";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { DroneFollowPanel } from "@/components/tactical/FlightControlDeck/manual/DroneFollowPanel";
import { store } from "@/store";
import { droneControlApi } from "@/services/api/droneControlApi";
import { reidApi } from "@/services/api/reidApi";
import { DRONE_FOLLOW } from "@/constants/tactical";
import { reidCandidateCards } from "@/utils/droneFollow";
import type { DroneControlStatus, DroneFollowTarget, ReIDCandidate, ReIDStatus } from "@/types";

vi.mock("@/services/api/droneControlApi", () => ({ droneControlApi: { followTargets: vi.fn(), followAvailability: vi.fn() } }));
vi.mock("@/services/api/reidApi", () => ({ reidApi: { status: vi.fn() } }));

const match = (id: number, similarity: number, extra: Partial<DroneFollowTarget> = {}): DroneFollowTarget => ({
  target_key: `person-${id}`, track_id: id, confidence: .9, followable: true,
  reid_target_key: "ground-1", reid_track_key: `track-${id}`, ground_track_id: 1, similarity, ...extra,
});
const picture = (id: number, rank: number, similarity: number): ReIDCandidate => ({
  track_key: `track-${id}`, track_id: id, rank, similarity, image: `data:image/jpeg;base64,${id}`, frame_idx: id, seen_at: id,
});
const reidStatus = (candidates: ReIDCandidate[]): ReIDStatus => ({
  status: "ready", message: "", model: "x-tfclip", threshold_configured: false, gallery_tracks: candidates.length,
  last_inference_ms: 10, generation: 1,
  targets: [{ target_key: "ground-1", ground_track_id: 1, image: "", samples: 8, required_samples: 8, state: "candidates", candidates }],
});
const status: DroneControlStatus = {
  mode: "tello", connected: true, flight_state: "airborne", control_mode: "manual",
  axes: { left_right: 0, forward_back: 0, up_down: 0, yaw: 0 }, input_expired: false, error: "",
};

it("shows the four best matches with pictures, best first, and skips matches without a picture", () => {
  const targets = [match(1, .4), match(2, .9), match(3, .7), match(4, .6), match(5, .8), match(6, .95)];
  const pictures = [1, 2, 3, 4, 5].map((id, rank) => picture(id, rank + 1, 0)); // person 6 has no picture yet
  const cards = reidCandidateCards(targets, reidStatus(pictures), DRONE_FOLLOW.maxCandidateCards);
  expect(cards.map(card => card.target.track_id)).toEqual([2, 5, 3, 4]);
  expect(reidCandidateCards(targets, null, 4)).toEqual([]);
});

beforeEach(() => {
  vi.useFakeTimers();
  vi.mocked(droneControlApi.followAvailability).mockResolvedValue({ available: true });
  vi.mocked(droneControlApi.followTargets).mockResolvedValue([match(7, .91), match(8, .62), match(9, .5, { followable: false })]);
  vi.mocked(reidApi.status).mockResolvedValue(reidStatus([picture(7, 1, .91), picture(8, 2, .62), picture(9, 3, .5)]));
});
afterEach(() => { cleanup(); vi.useRealTimers(); vi.clearAllMocks(); });

const panel = (flight: DroneControlStatus["flight_state"], onFollow = vi.fn()) => (
  <Provider store={store}><DroneFollowPanel status={{ ...status, flight_state: flight }} pending={false} ownsControl onFollow={onFollow} /></Provider>
);

it("locks and follows the chosen picture in one press once the drone is airborne", async () => {
  const onFollow = vi.fn();
  render(panel("airborne", onFollow));
  await act(async () => {});
  expect(screen.getAllByRole("img").map(image => image.getAttribute("alt"))).toEqual([
    "Candidate aerial person 7", "Candidate aerial person 8", "Candidate aerial person 9"]);
  const locks = screen.getAllByRole("button", { name: DRONE_FOLLOW.lockLabel }) as HTMLButtonElement[];
  expect(locks.map(button => button.disabled)).toEqual([false, false, true]); // the weak match cannot steer
  fireEvent.click(locks[1]);
  expect(onFollow).toHaveBeenCalledTimes(1);
  expect(onFollow.mock.calls[0][0]).toMatchObject({ track_id: 8, reid_track_key: "track-8" });
});

it("explains why Lock is unavailable while the drone is still on the ground", async () => {
  render(panel("landed"));
  await act(async () => {});
  const locks = screen.getAllByRole("button", { name: DRONE_FOLLOW.lockLabel }) as HTMLButtonElement[];
  expect(locks.every(button => button.disabled)).toBe(true);
  expect(screen.getAllByText(DRONE_FOLLOW.startBlockers.landed).length).toBeGreaterThan(0);
});
