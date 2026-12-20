import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { DroneFollowPanel } from "@/components/tactical/FlightControlDeck/manual/DroneFollowPanel";
import { droneControlApi } from "@/services/api/droneControlApi";
import { DRONE_FOLLOW } from "@/constants/tactical";
import type { DroneControlStatus, DroneFollowTarget } from "@/types";

vi.mock("@/services/api/droneControlApi", () => ({ droneControlApi: { followTargets: vi.fn(), followAvailability: vi.fn() } }));
// Candidate pictures have their own tests; here the panel runs without a ReID feed.
vi.mock("@/hooks/useReID", () => ({ useReID: () => ({ status: null }) }));
const person: DroneFollowTarget = { target_key: "visible-person", track_id: 7, confidence: .9, followable: true };
const candidate: DroneFollowTarget = { ...person, reid_target_key: "ground", reid_track_key: "aerial", ground_track_id: 2, similarity: .85 };
const status: DroneControlStatus = {
  mode: "simulation", connected: true, flight_state: "airborne", control_mode: "manual",
  axes: { left_right: 0, forward_back: 0, up_down: 0, yaw: 0 }, input_expired: false, error: "",
};
beforeEach(() => { vi.useFakeTimers(); vi.mocked(droneControlApi.followTargets).mockResolvedValue([person, candidate]); });
afterEach(() => { cleanup(); vi.useRealTimers(); vi.clearAllMocks(); });

it("requires deliberate target selection and takeoff; offers direct and ReID choices", async () => {
  const onFollow = vi.fn();
  const view = render(<DroneFollowPanel status={{ ...status, flight_state: "landed" }} pending={false} ownsControl onFollow={onFollow} />);
  await act(async () => {});
  const start = screen.getByRole("button", { name: "Start autonomous follow" }) as HTMLButtonElement;
  expect(start.disabled).toBe(true);
  const select = screen.getByRole("combobox");
  const options = screen.getAllByRole("option") as HTMLOptionElement[];
  expect(options).toHaveLength(2); // placeholder + ReID candidate; direct people live in the picker only
  fireEvent.change(select, { target: { value: options[1].value } });
  expect(start.disabled).toBe(true);
  view.rerender(<DroneFollowPanel status={status} pending={false} ownsControl onFollow={onFollow} />);
  fireEvent.click(start);
  expect(onFollow).toHaveBeenCalledWith(candidate);
  expect(onFollow).toHaveBeenCalledTimes(1);
});

it("keeps manual takeover available while following and shows target-loss feedback", async () => {
  const onFollow = vi.fn();
  const view = render(<DroneFollowPanel status={{ ...status, control_mode: "autonomous", follow: { state: "following", target_id: 7, reason: "Following" } }} pending={false} ownsControl onFollow={onFollow} />);
  await act(async () => {});
  expect((screen.getByRole("combobox") as HTMLSelectElement).disabled).toBe(true);
  fireEvent.click(screen.getByRole("button", { name: "Manual control" }));
  expect(onFollow).toHaveBeenCalledWith(null);
  view.rerender(<DroneFollowPanel status={{ ...status, follow: { state: "stopped", target_id: 7, reason: "Target lost. Select again." } }} pending={false} ownsControl onFollow={onFollow} />);
  expect(screen.getByRole("status").textContent).toContain("Target lost");
});

it("removes stale choices on a failed target poll", async () => {
  render(<DroneFollowPanel status={status} pending={false} ownsControl onFollow={vi.fn()} />);
  await act(async () => {});
  expect(screen.getAllByRole("option")).toHaveLength(2);
  vi.mocked(droneControlApi.followTargets).mockRejectedValueOnce(new Error("Offline"));
  await act(async () => { await vi.advanceTimersByTimeAsync(500); });
  expect(screen.getAllByRole("option")).toHaveLength(1);
  expect((screen.getByRole("button", { name: "Start autonomous follow" }) as HTMLButtonElement).disabled).toBe(true);
});

it("prompts when a ReID match is strong, and follows only after one click", async () => {
  const onFollow = vi.fn();
  render(<DroneFollowPanel status={status} pending={false} ownsControl onFollow={onFollow} />);
  await act(async () => {});
  expect(screen.getByText("Suspect re-identified, follow?")).toBeTruthy();
  expect(onFollow).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole("button", { name: "Follow suspect" }));
  expect(onFollow).toHaveBeenCalledWith(candidate);
  expect(onFollow).toHaveBeenCalledTimes(1);
});

it("keeps the prompt disabled until airborne and lets the operator dismiss it", async () => {
  const onFollow = vi.fn();
  const view = render(<DroneFollowPanel status={{ ...status, flight_state: "landed" }} pending={false} ownsControl onFollow={onFollow} />);
  await act(async () => {});
  expect((screen.getByRole("button", { name: "Follow suspect" }) as HTMLButtonElement).disabled).toBe(true);
  view.rerender(<DroneFollowPanel status={status} pending={false} ownsControl onFollow={onFollow} />);
  fireEvent.click(screen.getByRole("button", { name: "Dismiss" }));
  expect(screen.queryByText("Suspect re-identified, follow?")).toBeNull();
  expect(onFollow).not.toHaveBeenCalled();
});

it("shows no prompt for weak matches, direct selections, or while already following", async () => {
  vi.mocked(droneControlApi.followTargets).mockResolvedValue([person, { ...candidate, similarity: .2 }]);
  const view = render(<DroneFollowPanel status={status} pending={false} ownsControl onFollow={vi.fn()} />);
  await act(async () => {});
  expect(screen.queryByText("Suspect re-identified, follow?")).toBeNull();
  vi.mocked(droneControlApi.followTargets).mockResolvedValue([person, candidate]);
  view.rerender(<DroneFollowPanel status={{ ...status, control_mode: "autonomous", follow: { state: "following", target_id: 7, reason: "Following" } }} pending={false} ownsControl onFollow={vi.fn()} />);
  await act(async () => { await vi.advanceTimersByTimeAsync(500); });
  expect(screen.queryByText("Suspect re-identified, follow?")).toBeNull();
});

it("lets the operator pick an aerial person directly without ReID and follow them", async () => {
  const onFollow = vi.fn();
  vi.mocked(droneControlApi.followTargets).mockResolvedValue([person]);
  render(<DroneFollowPanel status={status} pending={false} ownsControl onFollow={onFollow} />);
  await act(async () => {});
  const chip = screen.getByRole("button", { name: "Person 7 · 90%" });
  expect(chip.getAttribute("aria-pressed")).toBe("true"); // the top person is preselected
  expect(screen.queryByRole("button", { name: /ReID/ })).toBeNull();
  fireEvent.click(chip);
  expect(screen.getByText("Mode: manual pick (ReID not used)")).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Start autonomous follow" }));
  expect(onFollow).toHaveBeenCalledWith(person);
});

it("shows every detected person, most confident first, marks the top one and the final selection", async () => {
  const people = [3, 1, 4, 2].map((id, i) => ({ ...person, target_key: `p${id}`, track_id: id, confidence: [.6, .9, .4, .75][i] }));
  vi.mocked(droneControlApi.followTargets).mockResolvedValue(people);
  render(<DroneFollowPanel status={status} pending={false} ownsControl onFollow={vi.fn()} />);
  await act(async () => {});
  const chips = screen.getAllByRole("button", { name: /^Person \d/ }).map(chip => chip.textContent);
  expect(chips).toEqual(["Person 1 · 90%", "Person 2 · 75%", "Person 3 · 60%", "Person 4 · 40%"]);
  expect(screen.getByText(/Top match: Person 1 · 90% · Selected: Person 1 · 90%/)).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Person 4 · 40%" }));
  expect(screen.getByText(/Selected: Person 4 · 40%/)).toBeTruthy();
});

it("a locked person with the drone still landed shows why Auto is off, and Auto works once airborne", async () => {
  const onFollow = vi.fn();
  const view = render(<DroneFollowPanel status={{ ...status, flight_state: "landed" }} pending={false} ownsControl onFollow={onFollow} />);
  await act(async () => {});
  const start = screen.getByRole("button", { name: "Start autonomous follow" }) as HTMLButtonElement;
  expect(start.disabled).toBe(true);
  expect(screen.getAllByText(/Take off first/).length).toBeGreaterThan(0);
  view.rerender(<DroneFollowPanel status={{ ...status, flight_state: "airborne" }} pending={false} ownsControl onFollow={onFollow} />);
  await act(async () => {});
  expect(start.disabled).toBe(false);
  fireEvent.click(start);
  expect(onFollow).toHaveBeenCalledWith(candidate); // the re-identified person is the default target
});

it("keeps the preselected person when two people swap the top confidence", async () => {
  const a = { ...person, target_key: "a", track_id: 30, confidence: .87 }, b = { ...person, target_key: "b", track_id: 25, confidence: .86 };
  vi.mocked(droneControlApi.followTargets).mockResolvedValue([a, b]);
  render(<DroneFollowPanel status={status} pending={false} ownsControl onFollow={vi.fn()} />);
  await act(async () => {});
  expect(screen.getByRole("button", { name: "Person 30 · 87%" }).getAttribute("aria-pressed")).toBe("true");
  vi.mocked(droneControlApi.followTargets).mockResolvedValue([{ ...a, confidence: .85 }, { ...b, confidence: .88 }]);
  await act(async () => { await vi.advanceTimersByTimeAsync(500); });
  expect(screen.getByRole("button", { name: "Person 30 · 85%" }).getAttribute("aria-pressed")).toBe("true");
  expect(screen.getByRole("button", { name: "Person 25 · 88%" }).getAttribute("aria-pressed")).toBe("false");
});

it("explains why nobody is listed when the source is recorded video", async () => {
  vi.mocked(droneControlApi.followTargets).mockResolvedValue([]);
  vi.mocked(droneControlApi.followAvailability).mockResolvedValue({ available: false, reason: "source_not_live" });
  render(<DroneFollowPanel status={status} pending={false} ownsControl onFollow={vi.fn()} />);
  await act(async () => {});
  expect(screen.getByText(/Recorded or simulated video cannot be followed/)).toBeTruthy();
});

it("clears the selection when the person leaves the view, so a returning ID is not silently re-selected", async () => {
  const low = { ...person, target_key: "low", track_id: 4, confidence: .6 };
  vi.mocked(droneControlApi.followTargets).mockResolvedValue([person, low]);
  render(<DroneFollowPanel status={status} pending={false} ownsControl onFollow={vi.fn()} />);
  await act(async () => {});
  fireEvent.click(screen.getByRole("button", { name: "Person 4 · 60%" }));
  vi.mocked(droneControlApi.followTargets).mockResolvedValueOnce([person]);
  await act(async () => { await vi.advanceTimersByTimeAsync(500); });
  vi.mocked(droneControlApi.followTargets).mockResolvedValue([person, low]);
  await act(async () => { await vi.advanceTimersByTimeAsync(500); });
  // Person 4 returned, but the operator's pick is gone: selection falls back to the top person.
  expect(screen.getByRole("button", { name: "Person 4 · 60%" }).getAttribute("aria-pressed")).toBe("false");
  expect(screen.getByRole("button", { name: "Person 7 · 90%" }).getAttribute("aria-pressed")).toBe("true");
});

it("lists an uncertain person but disables them, so Start can never be armed on someone the backend would refuse", async () => {
  const weak = { ...person, target_key: "weak", track_id: 9, confidence: .4, followable: false };
  vi.mocked(droneControlApi.followTargets).mockResolvedValue([person, weak]);
  render(<DroneFollowPanel status={status} pending={false} ownsControl onFollow={vi.fn()} />);
  await act(async () => {});
  const chip = screen.getByRole("button", { name: "Person 9 · 40%" }) as HTMLButtonElement;
  expect(chip.disabled).toBe(true);
  fireEvent.click(chip);
  expect(chip.getAttribute("aria-pressed")).toBe("false"); // the weak person can never become the selection
  expect(screen.getByText(/Selected: Person 7 · 90%/)).toBeTruthy();
  expect(screen.getByText(/Top match: Person 7 · 90%/)).toBeTruthy();
});

it("still lets the operator pick and start when an older backend omits the followable flag", async () => {
  const legacy = { target_key: person.target_key, track_id: person.track_id, confidence: person.confidence } as DroneFollowTarget;
  vi.mocked(droneControlApi.followTargets).mockResolvedValue([legacy]);
  const onFollow = vi.fn();
  render(<DroneFollowPanel status={status} pending={false} ownsControl onFollow={onFollow} />);
  await act(async () => {});
  fireEvent.click(screen.getByRole("button", { name: "Person 7 · 90%" }));
  fireEvent.click(screen.getByRole("button", { name: "Start autonomous follow" }));
  expect(onFollow).toHaveBeenCalledWith(legacy);
});


it("keeps the people list through one empty detection, then clears it when nobody returns", async () => {
  render(<DroneFollowPanel status={status} pending={false} ownsControl onFollow={vi.fn()} />);
  await act(async () => {});
  expect(screen.getByRole("button", { name: "Person 7 · 90%" })).toBeTruthy();
  vi.mocked(droneControlApi.followTargets).mockResolvedValue([]);
  await act(async () => { await vi.advanceTimersByTimeAsync(DRONE_FOLLOW.targetsPollMs); });
  expect(screen.getByRole("button", { name: "Person 7 · 90%" })).toBeTruthy(); // held, no flicker
  await act(async () => { await vi.advanceTimersByTimeAsync(DRONE_FOLLOW.targetHoldMs + DRONE_FOLLOW.targetsPollMs); });
  expect(screen.queryByRole("button", { name: "Person 7 · 90%" })).toBeNull();
});
