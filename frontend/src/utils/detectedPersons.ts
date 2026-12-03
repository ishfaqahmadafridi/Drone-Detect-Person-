import type { Detection } from "@/types";

/** Rounded top-left corner and size of a detection box, in frame pixels. */
export function personGeometry(person: Detection) {
  const [x1, y1, x2, y2] = person.bbox ?? [0, 0, 0, 0];
  return { x: Math.round(x1), y: Math.round(y1), width: Math.round(x2 - x1), height: Math.round(y2 - y1) };
}

/** Card highlight: an intruder outranks a selected target. */
export function personCardTone(person: Detection, selected: boolean): "intruder" | "selected" | "idle" {
  if (person.is_intruder) return "intruder";
  return selected ? "selected" : "idle";
}

/** Toggle one ID in a selection without mutating it. */
export function toggleId(ids: readonly number[], id: number): number[] {
  return ids.includes(id) ? ids.filter(value => value !== id) : [...ids, id];
}
