import { useEffect, useRef } from "react";
import { FOLLOW_DEMO } from "@/constants/tactical";

export function useFollowDemo(running: boolean) {
  const field = useRef<SVGGElement>(null);
  const walker = useRef<SVGGElement>(null);
  useEffect(() => {
    if (!running) return;
    const { centerX, centerY, periodMs, cameraLagMs } = FOLLOW_DEMO;
    const start = performance.now();
    let last = start, cameraX: number = centerX, cameraY: number = centerY;
    let animation = 0;
    function draw(now: number) {
      const phase = (now - start) * 2 * Math.PI / periodMs;
      const x = centerX + FOLLOW_DEMO.walkWidth * Math.sin(phase);
      const y = centerY + FOLLOW_DEMO.walkHeight * Math.sin(2 * phase);
      const fraction = 1 - Math.exp(-(now - last) / cameraLagMs);
      cameraX += (x - cameraX) * fraction;
      cameraY += (y - cameraY) * fraction;
      walker.current?.setAttribute("transform", `translate(${x} ${y})`);
      field.current?.setAttribute("transform", `translate(${centerX - cameraX} ${centerY - cameraY})`);
      last = now;
      animation = requestAnimationFrame(draw);
    }
    animation = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(animation);
  }, [running]);
  return { field, walker };
}
