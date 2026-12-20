import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { AerialModelSwitch } from "@/components/tactical/FlightControlDeck/manual/AerialModelSwitch";
import { streamApi } from "@/services/api/streamApi";
import type { AerialModelResponse } from "@/types";

vi.mock("@/services/api/streamApi", () => ({ streamApi: { getAerialModel: vi.fn(), setAerialModel: vi.fn() } }));
const general: AerialModelResponse = {
  active: "general",
  options: [{ id: "general", label: "General", filename: "yolo26n.pt" }, { id: "visdrone", label: "VisDrone", filename: "visdrone_person_best.pt" }],
};
beforeEach(() => { vi.mocked(streamApi.getAerialModel).mockResolvedValue(general); });
afterEach(() => { cleanup(); vi.clearAllMocks(); });

it("shows the active model and switches to the other one", async () => {
  vi.mocked(streamApi.setAerialModel).mockResolvedValue({ ...general, active: "visdrone", message: "Aerial model switched; tracking restarted." });
  render(<AerialModelSwitch following={false} />);
  await act(async () => {});
  expect((screen.getByRole("button", { name: "General" }) as HTMLButtonElement).disabled).toBe(true);
  fireEvent.click(screen.getByRole("button", { name: "VisDrone" }));
  await act(async () => {});
  expect(streamApi.setAerialModel).toHaveBeenCalledWith("visdrone");
  expect(screen.getByRole("button", { name: "VisDrone" }).getAttribute("aria-pressed")).toBe("true");
  expect(screen.getByRole("status").textContent).toContain("tracking restarted");
});

it("blocks switching while following and reports backend errors", async () => {
  render(<AerialModelSwitch following />);
  await act(async () => {});
  expect((screen.getByRole("button", { name: "VisDrone" }) as HTMLButtonElement).disabled).toBe(true);
  cleanup();
  vi.mocked(streamApi.setAerialModel).mockRejectedValue(new Error("boom"));
  render(<AerialModelSwitch following={false} />);
  await act(async () => {});
  fireEvent.click(screen.getByRole("button", { name: "VisDrone" }));
  await act(async () => {});
  expect(screen.getByRole("alert")).toBeTruthy();
});

it.each([[undefined], [null], ["<html>not json</html>"], [{}]])("renders nothing instead of crashing when the backend sends %j", async payload => {
  vi.mocked(streamApi.getAerialModel).mockResolvedValue(payload as unknown as AerialModelResponse);
  const view = render(<AerialModelSwitch following={false} />);
  await act(async () => {});
  expect(view.container.innerHTML).toBe("");
});

