import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { DroneFollowPanel } from "@/components/tactical/FlightControlDeck/manual/DroneFollowPanel";
import { droneControlApi } from "@/services/api/droneControlApi";
import type { DroneControlStatus, DroneFollowTarget } from "@/types";

vi.mock("@/services/api/droneControlApi", () => ({ droneControlApi: { followTargets: vi.fn() } }));
const person: DroneFollowTarget = { target_key: "visible-person", track_id: 7, confidence: .9 };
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
  expect(options).toHaveLength(3);
  fireEvent.change(select, { target: { value: options[2].value } });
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
  expect(screen.getAllByRole("option")).toHaveLength(3);
  vi.mocked(droneControlApi.followTargets).mockRejectedValueOnce(new Error("Offline"));
  await act(async () => { await vi.advanceTimersByTimeAsync(500); });
  expect(screen.getAllByRole("option")).toHaveLength(1);
  expect((screen.getByRole("button", { name: "Start autonomous follow" }) as HTMLButtonElement).disabled).toBe(true);
});
