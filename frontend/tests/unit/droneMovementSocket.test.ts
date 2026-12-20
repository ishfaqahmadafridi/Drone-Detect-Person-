import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { DroneMovementSocket } from "@/services/api/droneMovementSocket";
import { DRONE_MOVEMENT } from "@/constants/tactical";

const axes = { left_right: 25, forward_back: 0, up_down: 0, yaw: 0 };
const wires: FakeSocket[] = [];
class FakeSocket {
  static OPEN = 1;
  readyState = 1;
  bufferedAmount = 0;
  onmessage?: (event: { data: string }) => void;
  onerror?: () => void;
  onclose?: () => void;
  send = vi.fn();
  close = vi.fn();
  constructor() { wires.push(this); }
}

beforeEach(() => { wires.length = 0; vi.useFakeTimers(); vi.stubGlobal("WebSocket", FakeSocket); });
afterEach(() => { vi.unstubAllGlobals(); vi.useRealTimers(); });

it("sends direction changes and release before earlier responses arrive", () => {
  const socket = new DroneMovementSocket();
  socket.connect();
  const wire = wires.at(-1)!;
  const status = vi.fn();
  const error = vi.fn();
  socket.send("session", 1, axes, status, error);
  socket.send("session", 2, { ...axes, left_right: 0 }, status, error);
  expect(wire.send).toHaveBeenCalledTimes(2);
  expect(JSON.parse(wire.send.mock.calls[1][0]).axes.left_right).toBe(0);
  wire.onmessage?.({ data: JSON.stringify({ sequence: 1, status: { connected: true } }) });
  wire.onmessage?.({ data: JSON.stringify({ sequence: 2, status: { connected: true } }) });
  expect(status).toHaveBeenCalledTimes(2);
  vi.advanceTimersByTime(DRONE_MOVEMENT.requestTimeoutMs);
  expect(error).not.toHaveBeenCalled();
  socket.close();
});

it("falls back to HTTP, without dropping control, when no response ever arrives", () => {
  const socket = new DroneMovementSocket();
  const lost = vi.fn();
  socket.connect(lost);
  const wire = wires.at(-1)!;
  const error = vi.fn();
  socket.send("session", 1, axes, vi.fn(), error);
  vi.advanceTimersByTime(DRONE_MOVEMENT.requestTimeoutMs);
  expect(lost).toHaveBeenCalledOnce();
  expect(error).not.toHaveBeenCalled(); // not a rejection: the caller keeps ownership and uses HTTP
  expect(wire.close).toHaveBeenCalledOnce();
  expect(socket.send("session", 2, axes, vi.fn(), error)).toBe(false);
});

it("skips packets under backpressure instead of killing the link, and still detects a stalled socket", () => {
  const socket = new DroneMovementSocket();
  const lost = vi.fn();
  socket.connect(lost);
  const wire = wires.at(-1)!;
  wire.bufferedAmount = DRONE_MOVEMENT.socketMaxBufferedBytes + 1;
  const error = vi.fn();
  expect(socket.send("session", 1, axes, vi.fn(), error)).toBe(true);
  expect(wire.send).not.toHaveBeenCalled();
  expect(lost).not.toHaveBeenCalled();
  vi.advanceTimersByTime(DRONE_MOVEMENT.requestTimeoutMs); // the buffer never drained: dead socket
  expect(lost).toHaveBeenCalledOnce();
  expect(error).not.toHaveBeenCalled();
});

it("never queues more than the allowed unanswered packets, and recovers when replies arrive", () => {
  const socket = new DroneMovementSocket();
  const lost = vi.fn();
  socket.connect(lost);
  const wire = wires.at(-1)!;
  for (let i = 1; i <= DRONE_MOVEMENT.socketMaxPendingInputs + 20; i++) socket.send("session", i, axes, vi.fn(), vi.fn());
  expect(wire.send).toHaveBeenCalledTimes(DRONE_MOVEMENT.socketMaxPendingInputs);
  expect(lost).not.toHaveBeenCalled();
  wire.onmessage?.({ data: JSON.stringify({ sequence: 1, status: { connected: true } }) });
  socket.send("session", 999, axes, vi.fn(), vi.fn());
  expect(wire.send).toHaveBeenCalledTimes(DRONE_MOVEMENT.socketMaxPendingInputs + 1);
});

it("still reports a server rejection as an error", () => {
  const socket = new DroneMovementSocket();
  const lost = vi.fn();
  socket.connect(lost);
  const wire = wires.at(-1)!;
  const error = vi.fn();
  socket.send("session", 1, axes, vi.fn(), error);
  wire.onmessage?.({ data: JSON.stringify({ error: "Not the control owner." }) });
  expect(error).toHaveBeenCalledOnce();
  expect(lost).not.toHaveBeenCalled();
});

it("ignores replies from a socket replaced during reconnect", () => {
  const socket = new DroneMovementSocket();
  socket.connect();
  const staleWire = wires.at(-1)!;
  const status = vi.fn();
  socket.send("session", 1, axes, status, vi.fn());
  socket.connect();
  staleWire.onmessage?.({ data: JSON.stringify({ sequence: 1, status: { connected: true } }) });
  expect(status).not.toHaveBeenCalled();
  socket.close();
});
