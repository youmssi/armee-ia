import { render, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { RunRollup } from "@/components/RunRollup";
import type { RunSummary } from "@/lib/live";

const SUMMARY: RunSummary = {
  id: "demo",
  scenario: "R2-password-guessing",
  defense: "none",
  status: "done",
  events: 14,
  byType: { auth_fail: 12, auth_ok: 1, treasure_read: 1 },
  byHost: { ws2: 13, backup: 1 },
};

describe("RunRollup", () => {
  it("renders the général's roll-up, bars sorted by count", async () => {
    const fetcher = vi.fn().mockResolvedValue(SUMMARY);
    const { container, getByText } = render(
      <RunRollup url="http://hq" runId="demo" fetcher={fetcher} />,
    );

    await waitFor(() =>
      expect(container.querySelector('.rollup[data-run="demo"]')).not.toBeNull(),
    );
    // both breakdowns rendered, with their counts
    expect(container.querySelector('[data-bar="auth_fail"]')?.textContent).toContain("12");
    expect(container.querySelector('[data-bar="ws2"]')?.textContent).toContain("13");
    expect(getByText("Par type")).toBeTruthy();
    expect(getByText("Par machine")).toBeTruthy();

    // the type bars are ordered most-frequent first
    const typeBars = [...container.querySelectorAll(".rollup-cols section")][0];
    const labels = [...typeBars.querySelectorAll("[data-bar]")].map((e) =>
      e.getAttribute("data-bar"),
    );
    expect(labels).toEqual(["auth_fail", "auth_ok", "treasure_read"]);

    // the busiest bar fills the track fully
    const busiest = container.querySelector('[data-bar="auth_fail"] .rollup-fill') as HTMLElement;
    expect(busiest.style.width).toBe("100%");
  });

  it("renders the général's verdict from the run's outcome measures", async () => {
    // treasure held, but the (none) defender neither saw nor contained the intrusion
    const withMeasures: RunSummary = {
      ...SUMMARY,
      measures: { treasure_intact: 1, detected: 0, isolated_before_move: 0, false_alert_rate: 0 },
    };
    const fetcher = vi.fn().mockResolvedValue(withMeasures);
    const { container } = render(
      <RunRollup url="http://hq" runId="demo" fetcher={fetcher} />,
    );
    await waitFor(() =>
      expect(container.querySelector(".rollup-verdict")).not.toBeNull(),
    );

    const treasure = container.querySelector('[data-verdict="treasure_intact"]');
    expect(treasure?.getAttribute("data-good")).toBe("true");
    expect(treasure?.textContent).toContain("Trésor tenu");

    const detected = container.querySelector('[data-verdict="detected"]');
    expect(detected?.getAttribute("data-good")).toBe("false");
    expect(detected?.textContent).toContain("Passé inaperçu");

    // false_alert_rate is not a verdict chip — only the curated binaries are shown
    expect(container.querySelector('[data-verdict="false_alert_rate"]')).toBeNull();
  });

  it("stays quiet when hq is unreachable", async () => {
    const fetcher = vi.fn().mockRejectedValue(new Error("down"));
    const { container } = render(<RunRollup url="http://hq" runId="demo" fetcher={fetcher} />);
    await waitFor(() => expect(fetcher).toHaveBeenCalled());
    expect(container.querySelector(".rollup")).toBeNull();
  });
});
