import React from "react";
import { act, cleanup, renderHook } from "@testing-library/react";
import { Provider } from "react-redux";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { store } from "@/store";
import { setTelemetryData } from "@/store/slices/telemetrySlice";
import { useDetectedPersons } from "@/hooks/useDetectedPersons";
import { trackingApi } from "@/services/api/trackingApi";
import { personCardTone, personGeometry, toggleId } from "@/utils/detectedPersons";
import type { ChildrenProps, Detection } from "@/types";

vi.mock("@/services/api/trackingApi", () => ({ trackingApi: { setMode: vi.fn() } }));
const wrapper = ({ children }: ChildrenProps) => <Provider store={store}>{children}</Provider>;
const person = (id: number, extra: Partial<Detection> = {}): Detection =>
  ({ id, conf: 0.9, bbox: [10.4, 20.6, 50, 120], is_intruder: false, ...extra });

beforeEach(() => {
  vi.resetAllMocks();
  store.dispatch(setTelemetryData({ detections: [person(1), person(2, { is_intruder: true })], selected_target_ids: [], tracking_mode: "manual" }));
});
afterEach(cleanup);

it("computes card geometry and tone", () => {
  expect(personGeometry(person(1))).toEqual({ x: 10, y: 21, width: 40, height: 99 });
  expect(personCardTone(person(1, { is_intruder: true }), true)).toBe("intruder");
  expect(personCardTone(person(1), true)).toBe("selected");
  expect(toggleId([1, 2], 2)).toEqual([1]);
  expect(toggleId([1], 2)).toEqual([1, 2]);
});

it("locks a target through the backend and stores what it confirms", async () => {
  vi.mocked(trackingApi.setMode).mockResolvedValue({ status: "ok", mode: "manual", selected_ids: [2] });
  const { result } = renderHook(() => useDetectedPersons("ground"), { wrapper });
  expect(result.current.intruders).toBe(1);
  await act(async () => { await result.current.toggleLock(2); });
  expect(trackingApi.setMode).toHaveBeenCalledWith("manual", [2], "ground");
  expect(store.getState().telemetry.selected_target_ids).toEqual([2]);
});

it("keeps the old selection and shows an error when the backend refuses", async () => {
  vi.mocked(trackingApi.setMode).mockRejectedValue(new Error("nope"));
  const { result } = renderHook(() => useDetectedPersons("ground"), { wrapper });
  await act(async () => { await result.current.toggleLock(1); });
  expect(store.getState().telemetry.selected_target_ids).toEqual([]);
  expect(result.current.error).not.toBe("");
});

it("offers no locking on the aerial camera (the backend picks people on the ground only)", async () => {
  const { result } = renderHook(() => useDetectedPersons("aerial"), { wrapper });
  expect(result.current.canLock).toBe(false);
  await act(async () => { await result.current.toggleLock(1); });
  expect(trackingApi.setMode).not.toHaveBeenCalled();
});
