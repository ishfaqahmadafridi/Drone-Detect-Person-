import { getDroneMovementSocketUrl } from "@/constants/network";
import { DRONE_MOVEMENT } from "@/constants/tactical";
import type { DroneControlAxes, DroneMovementSocketPending, DroneMovementSocketReply } from "@/types";

/** Sends changes without waiting for a previous response, with bounded pending work. */
export class DroneMovementSocket {
  private socket: WebSocket | null = null;
  private pending = new Map<number, DroneMovementSocketPending>();
  private watchdog: ReturnType<typeof setTimeout> | null = null;
  private onTransportLost: (() => void) | null = null;

  /** `onLost` runs when the socket itself fails (timeout, close, overload): the caller falls back to HTTP. */
  connect(onLost?: () => void) {
    this.close();
    this.onTransportLost = onLost ?? null;
    if (typeof WebSocket === "undefined") return;
    try {
      const socket = new WebSocket(getDroneMovementSocketUrl());
      this.socket = socket;
      socket.onmessage = event => {
        if (this.socket !== socket) return;
        try {
          const reply: DroneMovementSocketReply = JSON.parse(event.data);
          if (reply.error) { this.reject(new Error(reply.error)); return; }
          const pending = reply.sequence === undefined ? undefined : this.pending.get(reply.sequence);
          if (pending && reply.status) {
            this.pending.delete(pending.sequence);
            this.clearWatchdog();
            pending.onStatus(reply.status);
            if (this.pending.size) this.startWatchdog();
          }
        } catch { this.lose(); }
      };
      socket.onerror = () => { if (this.socket === socket) this.lose(); };
      socket.onclose = () => { if (this.socket === socket) this.lose(); };
    } catch { this.close(); } // HTTP remains available if sockets cannot be opened.
  }

  send(sessionId: string, sequence: number, axes: DroneControlAxes,
    onStatus: DroneMovementSocketPending["onStatus"], onError: DroneMovementSocketPending["onError"], followHeartbeat = false): boolean {
    const socket = this.socket;
    if (!socket || socket.readyState !== WebSocket.OPEN) return false;
    if (socket.bufferedAmount > DRONE_MOVEMENT.socketMaxBufferedBytes ||
        this.pending.size >= DRONE_MOVEMENT.socketMaxPendingInputs) {
      // Backpressure: axes are a level, not an event, so skip this packet; the next heartbeat carries the newest state.
      // The watchdog still declares a stalled socket dead if no reply ever arrives.
      this.startWatchdog();
      return true;
    }
    this.pending.set(sequence, { sequence, onStatus, onError });
    try {
      socket.send(JSON.stringify({ session_id: sessionId, sequence, axes, ...(followHeartbeat ? { follow_heartbeat: true } : {}) }));
      this.startWatchdog();
    } catch { this.lose(); }
    return true;
  }

  private clearWatchdog() {
    if (this.watchdog) clearTimeout(this.watchdog);
    this.watchdog = null;
  }

  private startWatchdog() {
    if (!this.watchdog) this.watchdog = setTimeout(() => {
      this.lose();
    }, DRONE_MOVEMENT.requestTimeoutMs);
  }

  /** The server refused the input (not the owner, invalid): this is a real rejection, so report it. */
  private reject(error: Error) {
    const pending = [...this.pending.values()].at(-1);
    this.close();
    pending?.onError(error);
  }

  /** The socket itself failed. HTTP still reaches the same controller, so degrade instead of dropping control. */
  private lose() {
    const notify = this.onTransportLost;
    this.close();
    notify?.();
  }

  close() {
    const socket = this.socket;
    this.socket = null;
    this.pending.clear();
    this.clearWatchdog();
    this.onTransportLost = null;
    socket?.close();
  }
}
