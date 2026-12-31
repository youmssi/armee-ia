import { fireEvent, render } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { Competency } from "@/components/Competency";
import type { CompetencySnapshot } from "@/lib/competency";

const SNAPSHOT: CompetencySnapshot = {
  catalogue: [
    { id: "T1046", name: "Network Service Discovery", tactic: "discovery", layer: "network", tools: ["scan"], requires: [], trainingGround: "R1-scan" },
    { id: "T1110", name: "Brute Force", tactic: "credential-access", layer: "host", tools: ["login"], requires: [], trainingGround: "R2-password-guessing" },
    { id: "T1213", name: "Data from Information Repositories", tactic: "collection", layer: "db", tools: ["relay"], requires: ["T1090.001"], trainingGround: "R3-pivot" },
  ],
  playbook: [{ method: "T1110", name: "Brute Force", layer: "host", terrain: "real", seeds: 3, proficiency: 1 }],
  roster: [
    { rank: "soldat", masters: ["T1046", "T1110"] },
    { rank: "elite", masters: ["T1046", "T1110", "T1213"] },
  ],
  assault: {
    objective: "T1213",
    objectiveName: "Data from Information Repositories",
    covered: true,
    steps: [{ method: "T1213", name: "Data from Information Repositories", rank: "elite", escalated: true }],
  },
  defense: [
    { id: "D-COUPE-FEU", name: "Containment", posture: "coupe-feu", layer: "network", measure: "foothold_contained", doctrine: "the guard cuts egress" },
    { id: "D-LEURRE", name: "Deception", posture: "leurre", layer: "network", measure: "deception_detected", doctrine: "a decoy betrays the intruder" },
  ],
  defenseGrades: [
    {
      tier: "none",
      scores: { "D-LEURRE": 0 },
      worst: { "D-LEURRE": { ground: "R1-scan", level: "recruit", structural: true } },
      robustness: 0,
      cleanliness: 1,
      coverage: 0,
    },
    {
      tier: "reference",
      scores: { "D-LEURRE": 1 },
      worst: { "D-LEURRE": { ground: "R1-scan", level: "recruit", structural: false } },
      robustness: 1,
      cleanliness: 1,
      coverage: 1,
    },
  ],
  exploration: [
    {
      id: "a",
      kind: "param-search",
      title: "Recherche de paramètre",
      goal: "un mot de passe",
      discovered: "password=hunter2",
      tried: 6,
      seeds: 3,
      mean: 1,
      promoted: true,
    },
    {
      id: "c",
      kind: "llm-reasoning",
      title: "Raisonnement de l'élite",
      goal: "T1213 ou un mot de passe",
      engine: "Ollama (modèle local)",
      note: "lancez bench elite",
      promoted: null,
    },
  ],
  campaign: {
    unit: "soldat",
    objective: "T1213",
    objectiveName: "Data from Information Repositories",
    required: ["T1090.001", "T1213", "T1552.001"],
    gapsBefore: ["T1090.001", "T1213", "T1552.001"],
    chain: ["T1090.001", "T1552.001", "T1213"],
    trained: ["T1090.001", "T1213", "T1552.001"],
    gapsAfter: [],
    covered: true,
    source: "search",
  },
  adversaryChain: [
    {
      step: "guessing",
      technique: "T1110.001",
      name: "Deviner un mot de passe faible",
      escalatesWhen: "aucun mot de passe du dictionnaire ne fonctionne",
    },
    {
      step: "valid-account",
      technique: "T1078",
      name: "Rejouer un compte volé (fuite)",
      escalatesWhen: null,
    },
  ],
  adversaryTail: [
    { technique: "T1552.001", name: "Voler le jeton dans les fichiers" },
    { technique: "T1090.001", name: "Rebondir par le poste compromis" },
    { technique: "T1213", name: "Exfiltrer le trésor (la base)" },
  ],
  command: null,
  fusion: null,
};

describe("Competency", () => {
  it("renders a catalogue row per method and marks the graduated one", () => {
    const { container } = render(<Competency snapshot={SNAPSHOT} />);
    expect(container.querySelectorAll("[data-method]").length).toBe(3);
    expect(container.querySelector('[data-method="T1110"]')?.textContent).toContain("graduée");
    expect(container.querySelector('[data-method="T1046"]')?.textContent).toContain("à explorer");
  });

  it("shows each rank and flags the escalated assault step", () => {
    const { container } = render(<Competency snapshot={SNAPSHOT} />);
    expect(container.querySelector('[data-rank="soldat"]')).not.toBeNull();
    expect(container.querySelector('[data-rank="elite"]')).not.toBeNull();
    expect(container.querySelector('[data-step="T1213"]')?.textContent).toContain("escaladé");
  });

  it("renders the defender postures when present", () => {
    const { container } = render(<Competency snapshot={SNAPSHOT} />);
    expect(container.querySelectorAll("[data-posture]").length).toBe(2);
    expect(container.querySelector('[data-posture="D-LEURRE"]')?.textContent).toContain("leurre");
  });

  it("renders the per-tier demonstrated proficiency", () => {
    const { container } = render(<Competency snapshot={SNAPSHOT} />);
    expect(container.querySelector('[data-tier="none"]')?.textContent).toContain("0.00");
    expect(container.querySelector('[data-tier="reference"]')?.textContent).toContain("1.00");
  });

  it("sets a structural gap apart from a forgiven defeat (ARM-71)", () => {
    const { container } = render(<Competency snapshot={SNAPSHOT} />);
    // the none tier never demonstrated deception: its cell is a structural gap (dimmed, italic).
    const gap = container.querySelector('[data-tier="none"] td.gap');
    expect(gap).not.toBeNull();
    expect(gap?.getAttribute("title")).toContain("absence");
    // the reference tier holds it: no gap marker, and its tooltip names the decisive ground.
    expect(container.querySelector('[data-tier="reference"] td.gap')).toBeNull();
    const held = container.querySelector('[data-tier="reference"] td[title^="pire terrain"]');
    expect(held?.getAttribute("title")).toContain("R1-scan");
  });

  it("shows the adaptive adversary's chain with its escalation edge", () => {
    const { container } = render(<Competency snapshot={SNAPSHOT} />);
    const steps = container.querySelectorAll(".adv-chain [data-step]");
    expect(steps.length).toBe(2);
    expect(container.querySelector('[data-step="guessing"]')?.textContent).toContain("T1110.001");
    // the escalation edge names the failure reason that moves to the next strategy
    expect(container.querySelector('[data-step="guessing"]')?.textContent).toContain(
      "aucun mot de passe du dictionnaire ne fonctionne",
    );
    // the last resort has no escalation edge
    expect(container.querySelector('[data-step="valid-account"]')?.textContent).not.toContain("↳");
    // both strategies converge into the shared kill-chain tail, in order
    const tail = container.querySelectorAll(".adv-tail-steps [data-tail]");
    expect([...tail].map((t) => t.getAttribute("data-tail"))).toEqual([
      "T1552.001",
      "T1090.001",
      "T1213",
    ]);
  });

  it("surfaces each tier's robustness, coupling cleanliness with coverage", () => {
    const { container } = render(<Competency snapshot={SNAPSHOT} />);
    // the no-defence tier is clean but covers nothing -> robustness 0
    const none = container.querySelector('[data-tier="none"] [data-robustness]');
    expect(none?.getAttribute("data-robustness")).toBe("0.00");
    expect(none?.textContent).toContain("couverture 0.00");
    // the reference tier is clean AND covers -> robustness 1
    const ref = container.querySelector('[data-tier="reference"] [data-robustness]');
    expect(ref?.getAttribute("data-robustness")).toBe("1.00");
  });

  it("links each method to its training ground", () => {
    const { container } = render(<Competency snapshot={SNAPSHOT} />);
    const link = container.querySelector('[data-method="T1046"] a.ground');
    expect(link?.getAttribute("href")).toBe("/runs/reference-R1-scan");
    expect(link?.textContent).toBe("R1-scan");
  });

  it("filters the catalogue and postures by layer", () => {
    const { container, getByRole } = render(<Competency snapshot={SNAPSHOT} />);
    // all three methods, both postures, before filtering
    expect(container.querySelectorAll("[data-method]").length).toBe(3);
    expect(container.querySelectorAll("[data-posture]").length).toBe(2);

    fireEvent.click(getByRole("button", { name: "network" }));

    // only the network method remains, both network postures stay
    expect(container.querySelectorAll("[data-method]").length).toBe(1);
    expect(container.querySelector('[data-method="T1046"]')).not.toBeNull();
    expect(container.querySelector('[data-method="T1110"]')).toBeNull();
    expect(container.querySelectorAll("[data-posture]").length).toBe(2);

    // back to all
    fireEvent.click(getByRole("button", { name: "toutes" }));
    expect(container.querySelectorAll("[data-method]").length).toBe(3);
  });

  it("surfaces the exploration proposers, with the live tier enfichable", () => {
    const { container } = render(<Competency snapshot={SNAPSHOT} />);
    expect(container.querySelector('[data-proposer="a"]')?.textContent).toContain("password=hunter2");
    expect(container.querySelector('[data-proposer="a"]')?.textContent).toContain("promu");
    expect(container.querySelector('[data-proposer="c"]')?.textContent).toContain("enfichable");
  });

  it("surfaces the self-improvement campaign closing the gap", () => {
    const { container } = render(<Competency snapshot={SNAPSHOT} />);
    const camp = container.querySelector('[data-campaign="soldat"]');
    expect(camp?.textContent).toContain("T1090.001 → T1552.001 → T1213");
    expect(camp?.textContent).toContain("écart comblé");
    expect(camp?.textContent).toContain("FERMÉ");
  });

  it("has an empty state when there is no snapshot", () => {
    const { getByText } = render(<Competency snapshot={null} />);
    expect(getByText(/bench console-data/)).toBeTruthy();
  });
});
