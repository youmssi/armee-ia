import { render, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { FleetRollup } from "@/components/FleetRollup";
import type { FleetSummary } from "@/lib/live";

const FLEET: FleetSummary = {
  runs: 3,
  running: 2,
  done: 1,
  events: 40,
  byScenario: { R2: 2, R3: 1 },
  byDefense: { vanguard: 2, none: 1 },
};

describe("FleetRollup", () => {
  it("renders the battlefield totals and breakdowns", async () => {
    const fetcher = vi.fn().mockResolvedValue(FLEET);
    const { container } = render(<FleetRollup url="http://hq" fetcher={fetcher} />);

    await waitFor(() => expect(container.querySelector('.fleet[data-runs="3"]')).not.toBeNull());
    expect(container.querySelector('[data-stat="runs"]')?.textContent).toBe("3");
    expect(container.querySelector('[data-stat="running"]')?.textContent).toBe("2");
    expect(container.querySelector('[data-stat="done"]')?.textContent).toBe("1");
    expect(container.querySelector('[data-stat="events"]')?.textContent).toBe("40");
    // scenario chips, most-frequent first
    const chips = [...container.querySelectorAll(".fleet-row")][0].querySelectorAll("[data-chip]");
    expect([...chips].map((c) => c.getAttribute("data-chip"))).toEqual(["R2", "R3"]);
    expect(container.querySelector('[data-chip="R2"]')?.textContent).toContain("2");
  });

  it("counts the intruders the fleet faced by archetype", async () => {
    const withIntruders: FleetSummary = { ...FLEET, byArchetype: { soldat: 2, eclaireur: 1 } };
    const fetcher = vi.fn().mockResolvedValue(withIntruders);
    const { container } = render(<FleetRollup url="http://hq" fetcher={fetcher} />);
    await waitFor(() => expect(container.querySelector(".fleet-intruders")).not.toBeNull());

    const soldier = container.querySelector('[data-archetype="soldat"]');
    expect(soldier?.textContent).toContain("soldat");
    expect(soldier?.textContent).toContain("2");
    expect(container.querySelector('[data-archetype="eclaireur"]')?.textContent).toContain("1");
  });

  it("shows no intruder row when no run faced an implant", async () => {
    const fetcher = vi.fn().mockResolvedValue({ ...FLEET, byArchetype: {} });
    const { container } = render(<FleetRollup url="http://hq" fetcher={fetcher} />);
    await waitFor(() => expect(container.querySelector(".fleet")).not.toBeNull());
    expect(container.querySelector(".fleet-intruders")).toBeNull();
  });

  it("renders the battlefield verdict from the fleet outcomes", async () => {
    const withOutcomes: FleetSummary = {
      ...FLEET,
      outcomes: {
        treasure_intact: { held: 3, total: 4 },
        detected: { held: 1, total: 4 },
      },
    };
    const fetcher = vi.fn().mockResolvedValue(withOutcomes);
    const { container } = render(<FleetRollup url="http://hq" fetcher={fetcher} />);
    await waitFor(() => expect(container.querySelector(".fleet-outcomes")).not.toBeNull());

    const treasure = container.querySelector('[data-outcome="treasure_intact"]');
    expect(treasure?.getAttribute("data-good")).toBe("true"); // 3 of 4 held — a majority
    expect(treasure?.textContent).toContain("3/4");

    const detected = container.querySelector('[data-outcome="detected"]');
    expect(detected?.getAttribute("data-good")).toBe("false"); // 1 of 4 — a minority
    expect(detected?.textContent).toContain("1/4");

    // the verdict row sits before the scenario breakdown
    const firstLead = container.querySelector(".fleet-breakdowns .fleet-lead")?.textContent;
    expect(firstLead).toBe("verdict");
  });

  it("stays quiet when hq is unreachable or has no runs", async () => {
    const down = vi.fn().mockRejectedValue(new Error("down"));
    const { container, rerender } = render(<FleetRollup url="http://hq" fetcher={down} />);
    await waitFor(() => expect(down).toHaveBeenCalled());
    expect(container.querySelector(".fleet")).toBeNull();

    const empty = vi.fn().mockResolvedValue({ ...FLEET, runs: 0 });
    rerender(<FleetRollup url="http://hq2" fetcher={empty} />);
    await waitFor(() => expect(empty).toHaveBeenCalled());
    expect(container.querySelector(".fleet")).toBeNull();
  });
});
