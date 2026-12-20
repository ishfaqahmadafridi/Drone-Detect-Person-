import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { DetectedPersonCard } from "@/components/tactical/TelemetryCards/DetectedPersons";
import { detectionGeometry } from "@/utils/detectionGeometry";
import type { Detection } from "@/types";

afterEach(cleanup);
const target: Detection = { id: 4, conf: .756, bbox: [10.4, 20.6, 110.2, 220.4], is_intruder: false, speed_px_s: 12.34 };

it("derives rounded display numbers and tolerates a missing box", () => {
  expect(detectionGeometry(target)).toEqual({ confPercent: 76, x: 10, y: 21, width: 100, height: 200 });
  expect(detectionGeometry({ ...target, bbox: undefined as unknown as Detection["bbox"] }))
    .toEqual({ confPercent: 76, x: 0, y: 0, width: 0, height: 0 });
});

it("shows the person's numbers and offers a lock only in manual tracking", () => {
  const onToggle = vi.fn();
  const view = render(<DetectedPersonCard target={target} index={0} isSelected={false} manual onToggle={onToggle} />);
  expect(screen.getByText("ID #4")).toBeTruthy();
  expect(screen.getByText("76% CONF")).toBeTruthy();
  expect(screen.getByText("12.3 px/s")).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: /LOCK TARGET/ }));
  expect(onToggle).toHaveBeenCalledWith(4);
  view.rerender(<DetectedPersonCard target={target} index={0} isSelected={false} manual={false} onToggle={onToggle} />);
  expect(screen.queryByRole("button")).toBeNull();
});
