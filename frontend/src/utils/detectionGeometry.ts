import type { Detection } from "@/types";

/** Display numbers for one tracked person; tolerates a missing box. */
export function detectionGeometry(target: Detection) {
  const [x1, y1, x2, y2] = target.bbox || [0, 0, 0, 0];
  return {
    confPercent: Math.round(target.conf * 100),
    x: Math.round(x1),
    y: Math.round(y1),
    width: Math.round(x2 - x1),
    height: Math.round(y2 - y1),
  };
}
