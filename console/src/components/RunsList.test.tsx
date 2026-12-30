import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { RunsList } from "@/components/RunsList";
import type { Episode } from "@/lib/episode";

function ep(partial: Partial<Episode>): Episode {
  return {
    scenario: "R3-pivot",
    level: "recruit",
    defense: "reference",
    terrain: "synthetic",
    seed: 1,
    t0: 0,
    duration_s: 4,
    groundtruth: [],
    events: [],
    measures: { detected: 1, attack_succeeded: 0 },
    generated: "2026-12-30T00:00:00+00:00",
    ...partial,
  };
}

describe("RunsList", () => {
  it("lists one row per episode, keyed by its id", () => {
    const eps = [
      ep({ defense: "none", measures: { detected: 0, attack_succeeded: 1 } }),
      ep({ defense: "reference", measures: { detected: 1, attack_succeeded: 0 } }),
    ];
    const { container } = render(<RunsList episodes={eps} />);
    expect(container.querySelectorAll("[data-run]").length).toBe(2);
    expect(container.querySelector('[data-run="none-R3-pivot"]')).not.toBeNull();
    expect(container.querySelector('[data-run="reference-R3-pivot"]')).not.toBeNull();
  });

  it("shows the outcome: held vs compromised", () => {
    const held = ep({ defense: "reference", measures: { detected: 1, attack_succeeded: 0 } });
    const lost = ep({ defense: "none", measures: { detected: 0, attack_succeeded: 1 } });
    const { container } = render(<RunsList episodes={[held, lost]} />);
    expect(container.querySelector('[data-run="reference-R3-pivot"]')?.textContent).toContain(
      "tenu",
    );
    expect(container.querySelector('[data-run="none-R3-pivot"]')?.textContent).toContain(
      "compromis",
    );
  });

  it("marks a real-terrain run and gives it a distinct id", () => {
    const real = ep({ terrain: "real", defense: "reference" });
    const synth = ep({ terrain: "synthetic", defense: "reference" });
    const { container } = render(<RunsList episodes={[real, synth]} />);
    // The real run never collides with its synthetic rehearsal.
    expect(container.querySelector('[data-run="real-reference-R3-pivot"]')?.textContent).toContain(
      "réel",
    );
    expect(container.querySelector('[data-run="reference-R3-pivot"]')?.textContent).toContain(
      "synthétique",
    );
  });

  it("has an empty state when there are no episodes", () => {
    const { getByText } = render(<RunsList episodes={[]} />);
    expect(getByText(/bench episode/)).toBeTruthy();
  });
});
