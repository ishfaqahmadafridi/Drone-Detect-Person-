import { act, cleanup, render, renderHook, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { healthApi } from "@/services/api/healthApi";
import { useBackendCompatibility } from "@/hooks/useBackendCompatibility";
import { BackendVersionBanner } from "@/components/tactical/dashboard/BackendVersionBanner";
import { API_CONTRACT } from "@/constants/tactical";
import { isCompatibleBackend } from "@/utils/backendContract";

vi.mock("@/services/api/healthApi", () => ({ healthApi: { get: vi.fn() } }));
beforeEach(() => { vi.mocked(healthApi.get).mockReset(); });
afterEach(cleanup);

it("accepts only the exact contract version", () => {
  expect(isCompatibleBackend(2, 2)).toBe(true);
  expect(isCompatibleBackend(1, 2)).toBe(false);
  expect(isCompatibleBackend(null, 2)).toBe(false);
  expect(isCompatibleBackend(undefined, 2)).toBe(false);
});

it("flags a backend that reports no version (an old build) as outdated", async () => {
  vi.mocked(healthApi.get).mockResolvedValue({ status: "online" });
  const { result } = renderHook(() => useBackendCompatibility());
  await act(async () => {});
  expect(result.current.outdated).toBe(true);
  expect(result.current.backendVersion).toBeNull();
});

it("is quiet when the version matches", async () => {
  vi.mocked(healthApi.get).mockResolvedValue({ status: "online", contract_version: API_CONTRACT.expectedVersion });
  const { result } = renderHook(() => useBackendCompatibility());
  await act(async () => {});
  expect(result.current.outdated).toBe(false);
});

it("does not call an unreachable backend outdated", async () => {
  vi.mocked(healthApi.get).mockImplementation(() => Promise.reject(new Error("offline")));
  const { result } = renderHook(() => useBackendCompatibility());
  await act(async () => {});
  expect(result.current.outdated).toBe(false);
});

it("tells the operator how to restart the backend", () => {
  render(<BackendVersionBanner backendVersion={null} expectedVersion={2} />);
  const alert = screen.getByRole("alert");
  expect(alert.textContent).toContain("out of date");
  expect(alert.textContent).toContain("needs version 2");
  expect(alert.textContent).toContain("uvicorn");
});
