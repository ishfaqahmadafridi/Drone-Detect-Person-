"use client";

import { useId } from "react";
import { useFollowDemo } from "@/hooks/useFollowDemo";
import { useToggle } from "@/hooks/useToggle";
import { VIDEO_TESTING } from "@/constants/tactical";

export function FollowDemo() {
  const [running, setRunning] = useToggle(false);
  const grid = useId().replace(/:/g, "");
  const { field, walker } = useFollowDemo(running);
  return (
    <section className="space-y-2 rounded-xl border p-4" aria-label="Virtual camera follow demo">
      <h2 className="font-semibold">Virtual camera follow demo</h2>
      <p className="text-sm">Follow a simulated walker around a field.</p>
      <button className={VIDEO_TESTING.buttonClass} onClick={() => setRunning(!running)}>
        {running ? "Stop demo" : "Start follow demo"}
      </button>
      {running && <svg viewBox="0 0 300 150" role="img" aria-label="A virtual camera pans across a field following a synthetic walker">
        <defs><pattern id={grid} width="24" height="24" patternUnits="userSpaceOnUse">
          <path d="M24 0H0V24" fill="none" stroke="currentColor" opacity=".25" />
        </pattern></defs>
        <g ref={field}>
          <rect x="-150" y="-100" width="620" height="400" fill={`url(#${grid})`} />
          <g ref={walker} transform="translate(150 75)">
            <circle cy="-7" r="4" fill="currentColor" />
            <path d="M0 -2V6M-6 2L0 0L6 2M0 6L-5 12M0 6L5 12" fill="none" stroke="currentColor" strokeWidth="2" />
            <rect x="-12" y="-15" width="24" height="31" rx="3" stroke="currentColor" fill="none" />
          </g>
        </g>
      </svg>}
    </section>
  );
}
