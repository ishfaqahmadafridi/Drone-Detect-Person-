import React from "react";
import { act, cleanup, renderHook, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { useFlightMode } from "@/hooks/useFlightMode";
import { autopilotApi } from "@/services/api/autopilotApi";
import { FLIGHT_MODE_UI } from "@/constants/tactical";
import { formatMatchScore, isAutopilotFlying } from "@/utils/autopilot";
import type { AutopilotPhase, AutopilotStatus, ChildrenProps } from "@/types";

vi.mock("@/services/api/autopilotApi", () => ({ autopilotApi: { status: vi.fn(), setMode: vi.fn(), emergency: vi.fn() } }));

const status = (mode: AutopilotStatus["mode"], phase: AutopilotPhase = mode === "auto" ? "waiting" : "off"): AutopilotStatus => ({
  mode, phase, message: "", checks: [], ground_target_id: null, locked_track_id: null, similarity: null,
});

let client: QueryClient;
const wrapper = ({ children }: ChildrenProps) => <QueryClientProvider client={client}>{children}</QueryClientProvider>;

beforeEach(() => {
  vi.resetAllMocks();
  client = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
});
afterEach(() => { cleanup(); client.clear(); vi.unstubAllGlobals(); });

async function mounted(current: AutopilotStatus) {
  vi.mocked(autopilotApi.status).mockResolvedValue(current);
  const hook = renderHook(() => useFlightMode(), { wrapper });
  await waitFor(() => expect(hook.result.current.status).toEqual(current));
  return hook;
}

describe("autopilot utils", () => {
  it("knows when Auto has the drone in the air", () => {
    expect(isAutopilotFlying(status("auto", "following"))).toBe(true);
    expect(isAutopilotFlying(status("auto", "waiting"))).toBe(false);
    expect(isAutopilotFlying(status("manual"))).toBe(false);
    expect(isAutopilotFlying(null)).toBe(false);
  });

  it("formats match scores without pretending they are probabilities", () => {
    expect(formatMatchScore(0.8234)).toBe("0.82");
    expect(formatMatchScore(null)).toBe("—");
    expect(formatMatchScore(Number.NaN)).toBe("—");
  });
});

describe("useFlightMode", () => {
  it("defaults to Manual before the backend answers", () => {
    vi.mocked(autopilotApi.status).mockReturnValue(new Promise(() => {}));
    const { result } = renderHook(() => useFlightMode(), { wrapper });
    expect(result.current.mode).toBe("manual");
  });

  it("asks for approval before Auto and does nothing when declined", async () => {
    const confirm = vi.fn().mockReturnValue(false);
    vi.stubGlobal("confirm", confirm);
    const { result } = await mounted(status("manual"));
    let switched = true;
    await act(async () => { switched = await result.current.changeMode("auto"); });
    expect(confirm).toHaveBeenCalledWith(FLIGHT_MODE_UI.confirmAuto);
    expect(switched).toBe(false);
    expect(autopilotApi.setMode).not.toHaveBeenCalled();
  });

  it("switches to Auto once approved and shares the new status", async () => {
    vi.stubGlobal("confirm", vi.fn().mockReturnValue(true));
    vi.mocked(autopilotApi.setMode).mockResolvedValue(status("auto"));
    const { result } = await mounted(status("manual"));
    vi.mocked(autopilotApi.status).mockResolvedValue(status("auto"));
    await act(async () => { expect(await result.current.changeMode("auto")).toBe(true); });
    await waitFor(() => expect(result.current.mode).toBe("auto"));
  });

  it("warns before leaving Auto mid-flight, but not for an explicit take-control", async () => {
    const confirm = vi.fn().mockReturnValue(true);
    vi.stubGlobal("confirm", confirm);
    vi.mocked(autopilotApi.setMode).mockResolvedValue(status("manual"));
    const { result } = await mounted(status("auto", "following"));
    await act(async () => { await result.current.changeMode("manual", { confirmed: true }); });
    expect(confirm).not.toHaveBeenCalled();
    expect(autopilotApi.setMode).toHaveBeenCalledWith("manual", expect.anything());
  });

  it("reports a failed switch as an error instead of throwing", async () => {
    vi.stubGlobal("confirm", vi.fn().mockReturnValue(true));
    vi.mocked(autopilotApi.setMode).mockRejectedValue(new Error("server down"));
    const { result } = await mounted(status("manual"));
    await act(async () => { expect(await result.current.changeMode("auto")).toBe(false); });
    await waitFor(() => expect(result.current.error).not.toBe(""));
  });

  it("sends EMERGENCY only after confirmation", async () => {
    const confirm = vi.fn().mockReturnValueOnce(false).mockReturnValueOnce(true);
    vi.stubGlobal("confirm", confirm);
    vi.mocked(autopilotApi.emergency).mockResolvedValue(status("manual"));
    const { result } = await mounted(status("auto", "following"));
    act(() => result.current.confirmEmergency());
    expect(autopilotApi.emergency).not.toHaveBeenCalled();
    act(() => result.current.confirmEmergency());
    await waitFor(() => expect(autopilotApi.emergency).toHaveBeenCalledTimes(1));
  });
});
