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

  it("names the implant archetype a run faced (ARM-79)", () => {
    const step = (phase: string) => ({ ts: 0, phase, ok: true });
    const soldier = ep({
      scenario: "RR3-pivot",
      terrain: "real",
      groundtruth: [step("initial_access"), step("lateral_movement"), step("objective")],
    });
    const scout = ep({
      scenario: "RR6-spy",
      terrain: "real",
      groundtruth: [step("initial_access"), step("command_and_control")],
    });
    const guesser = ep({ scenario: "RR2", terrain: "real", groundtruth: [step("initial_access")] });
    const { container } = render(<RunsList episodes={[soldier, scout, guesser]} />);
    const cell = (id: string) =>
      container.querySelector(`[data-run="${id}"] [data-archetype]`) as HTMLElement;
    expect(cell("real-reference-RR3-pivot").getAttribute("data-archetype")).toBe("soldat");
    expect(cell("real-reference-RR6-spy").getAttribute("data-archetype")).toBe("eclaireur");
    // A guesser drops no implant: no badge.
    expect(cell("real-reference-RR2").getAttribute("data-archetype")).toBe("");
  });

  it("classes a Caldera intruder stopped before its planned pivot by its plan (ARM-90)", () => {
    const step = (phase: string) => ({ ts: 0, phase, ok: true });
    const stopped = ep({
      scenario: "RRC-caldera-pivot",
      terrain: "real",
      groundtruth: [step("initial_access"), step("recon"), step("credential_access")],
      intent: ["recon", "credential_access", "lateral_movement", "objective"],
    });
    const { container } = render(<RunsList episodes={[stopped]} />);
    const cell = container.querySelector(
      '[data-run="real-reference-RRC-caldera-pivot"] [data-archetype]',
    ) as HTMLElement;
    expect(cell.getAttribute("data-archetype")).toBe("soldat");
  });

  it("has an empty state when there are no episodes", () => {
    const { getByText } = render(<RunsList episodes={[]} />);
    expect(getByText(/bench episode/)).toBeTruthy();
  });
});
