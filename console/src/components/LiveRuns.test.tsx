import { fireEvent, render, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { LiveRuns } from "@/components/LiveRuns";
import type { RunInfo } from "@/lib/live";

const RUNS: RunInfo[] = [
  { id: "none-R3-pivot", scenario: "R3-pivot", defense: "none", status: "running", events: 12 },
  { id: "vanguard-R1-scan", scenario: "R1-scan", defense: "vanguard", status: "done", events: 7 },
];

describe("LiveRuns", () => {
  it("lists hq runs and follows the one clicked", async () => {
    const onFollow = vi.fn();
    const fetcher = vi.fn().mockResolvedValue(RUNS);
    const { getByText, container } = render(
      <LiveRuns url="http://hq" onFollow={onFollow} fetcher={fetcher} />,
    );

    await waitFor(() => expect(container.querySelector('[data-run="none-R3-pivot"]')).not.toBeNull());
    expect(getByText("● en cours")).toBeTruthy();
    expect(getByText("terminé")).toBeTruthy();

    fireEvent.click(getByText("R3-pivot · none"));
    expect(onFollow).toHaveBeenCalledWith("none-R3-pivot");
  });

  it("shows hq offline when the fetch fails", async () => {
    const fetcher = vi.fn().mockRejectedValue(new Error("down"));
    const { getByText } = render(<LiveRuns url="http://hq" onFollow={() => {}} fetcher={fetcher} />);
    await waitFor(() => expect(getByText("hq hors ligne")).toBeTruthy());
  });
});
