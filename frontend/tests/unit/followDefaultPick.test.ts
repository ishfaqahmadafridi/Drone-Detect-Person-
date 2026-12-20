import { expect, it } from "vitest";
import { DRONE_FOLLOW } from "@/constants/tactical";
import { followOptionKey, isReidKey, topFollowableKey } from "@/utils/droneFollow";
import type { DroneFollowTarget } from "@/types";

const person = (id: number, confidence: number, extra: Partial<DroneFollowTarget> = {}): DroneFollowTarget => ({
  target_key: `person-${id}`, track_id: id, confidence, followable: true, ...extra,
});
const match = (id: number, similarity: number, extra: Partial<DroneFollowTarget> = {}) =>
  person(id, .6, { reid_target_key: "ground-1", reid_track_key: `track-${id}`, ground_track_id: 1, similarity, ...extra });
const min = DRONE_FOLLOW.suggestMinSimilarity;

it("defaults to the strongest re-identified person, not the most confident detection", () => {
  const targets = [person(1, .95), match(2, min + .1), match(3, min + .3)];
  expect(topFollowableKey(targets, min)).toBe(followOptionKey(targets[2]));
});

it("falls back to the most confident steerable person when no match is strong enough", () => {
  const targets = [person(1, .7), person(2, .95), match(3, min - .2)];
  expect(topFollowableKey(targets, min)).toBe(followOptionKey(targets[1]));
  expect(topFollowableKey([person(4, .9, { followable: false })], min)).toBe("");
});

it("names ReID keys apart from plain detections", () => {
  const targets = [person(1, .9), match(2, .9)];
  expect(isReidKey(targets, followOptionKey(targets[1]))).toBe(true);
  expect(isReidKey(targets, followOptionKey(targets[0]))).toBe(false);
});
