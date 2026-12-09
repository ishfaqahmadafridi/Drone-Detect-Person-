"use client";

import { useSyncExternalStore } from "react";
import { formatUtcTime } from "@/utils";
import { TELEMETRY_DISPLAY } from "@/constants/tactical";

let listeners: Array<() => void> = [];
let intervalId: ReturnType<typeof setInterval> | null = null;
let cachedTime = formatUtcTime();

function updateClock() {
  const nextTime = formatUtcTime();
  if (nextTime === cachedTime) return;
  cachedTime = nextTime;
  listeners.forEach(listener => listener());
}

const getSnapshot = () => cachedTime;

function subscribe(callback: () => void) {
  listeners.push(callback);
  if (listeners.length === 1 && typeof window !== "undefined") {
    updateClock();
    intervalId = setInterval(updateClock, TELEMETRY_DISPLAY.millisecondsPerSecond);
  }
  return () => {
    listeners = listeners.filter((l) => l !== callback);
    if (listeners.length === 0 && intervalId !== null) {
      clearInterval(intervalId);
      intervalId = null;
    }
  };
}

export const useSystemClock = (placeholder = "--:--:--") => {
  const utcTime = useSyncExternalStore(
    subscribe,
    getSnapshot,
    () => placeholder
  );

  const isMounted = useSyncExternalStore(
    () => () => {},
    () => true,
    () => false
  );

  return {
    utcTime,
    timeStr: utcTime,
    isMounted,
  };
};

export default useSystemClock;
