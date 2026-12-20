import type { ReactNode } from "react";
import { act, renderHook } from "@testing-library/react";
import { Provider } from "react-redux";
import { expect, it } from "vitest";
import { store } from "@/store";
import { useActionGuard } from "@/hooks/useActionGuard";
import { droneConnectionMessage, droneTelemetryTiles } from "@/utils/droneMovement";
import { DRONE_MOVEMENT } from "@/constants/tactical";
import type { DroneControlStatus } from "@/types";

const wrapper = ({ children }: { children: ReactNode }) => <Provider store={store}>{children}</Provider>;

it("reports a failed action instead of leaving a dead button, then clears on success", async () => {
  const { result } = renderHook(() => useActionGuard(), { wrapper });
  let ok = true;
  await act(async () => { ok = await result.current(async () => { throw new Error("offline"); }, "Could not switch."); });
  expect(ok).toBe(false);
  expect(store.getState().ui.actionError).toBe("Could not switch. offline");
  await act(async () => { ok = await result.current(async () => {}, "Could not switch."); });
  expect(ok).toBe(true);
  expect(store.getState().ui.actionError).toBe("");
});

function tello(temp: number, fresh: boolean): DroneControlStatus {
  return {
    mode: "tello", connected: true, flight_state: "landed",
    telemetry: { battery_percent: 80, height_cm: 0, temperature_high_c: temp, fresh, age_s: fresh ? 0.1 : 9 },
  } as unknown as DroneControlStatus;
}

it("warns on a hot drone and says plainly when the link is lost", () => {
  const temp = (value: number) => droneTelemetryTiles(tello(value, true)).find(tile => tile.label === "Temp");
  expect(temp(DRONE_MOVEMENT.highTempC - 1)?.warn).toBe(false);
  expect(temp(DRONE_MOVEMENT.highTempC)?.warn).toBe(true);
  expect(droneConnectionMessage(tello(40, false), false, "")).toBe(DRONE_MOVEMENT.linkLostMessage);
  expect(droneConnectionMessage(tello(40, true), false, "")).toContain("SDK connected");
});
