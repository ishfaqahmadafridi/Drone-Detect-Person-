import { describe, expect, it } from "vitest";
import { followStartBlocker } from "@/utils/droneFollow";

const ready = { connected: true, pending: false, airborne: true, canStart: true };

describe("followStartBlocker", () => {
  it("allows start only when every condition is met", () => expect(followStartBlocker(ready)).toBeNull());
  it.each([
    [{ connected: false }, "disconnected"], [{ pending: true }, "busy"],
    [{ airborne: false }, "landed"], [{ canStart: false }, "no_target"],
  ] as const)("reports %j as %s", (change, expected) => expect(followStartBlocker({ ...ready, ...change })).toBe(expected));
  it("names the first unmet condition", () => expect(followStartBlocker({ connected: true, pending: false, airborne: false, canStart: false })).toBe("landed"));
});
