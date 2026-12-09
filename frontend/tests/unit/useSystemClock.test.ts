import { act, cleanup, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { useSystemClock } from "@/hooks/useSystemClock";

beforeEach(() => {
  vi.useFakeTimers();
  vi.setSystemTime(new Date("2026-12-09T12:00:00Z"));
});
afterEach(() => { cleanup(); vi.useRealTimers(); });

it("keeps its snapshot stable between clock ticks, even when rendering crosses a second", () => {
  const { result, rerender } = renderHook(() => useSystemClock());
  expect(result.current.timeStr).toBe("12:00:00");
  vi.setSystemTime(new Date("2026-12-09T12:00:01Z"));
  rerender();
  expect(result.current.timeStr).toBe("12:00:00");
  act(() => { vi.advanceTimersByTime(1000); });
  expect(result.current.timeStr).toBe("12:00:02");
});

it("shares a single timer and refreshes after all subscribers have been absent", () => {
  const first = renderHook(() => useSystemClock());
  const second = renderHook(() => useSystemClock());
  expect(vi.getTimerCount()).toBe(1);
  first.unmount();
  act(() => { vi.advanceTimersByTime(1000); });
  expect(second.result.current.timeStr).toBe("12:00:01");
  second.unmount();
  expect(vi.getTimerCount()).toBe(0);
  vi.setSystemTime(new Date("2026-12-09T13:00:00Z"));
  const resumed = renderHook(() => useSystemClock());
  expect(resumed.result.current.timeStr).toBe("13:00:00");
});
