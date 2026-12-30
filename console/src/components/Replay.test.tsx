import { fireEvent, render } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { Replay } from "@/components/Replay";
import type { Episode } from "@/lib/episode";
import type { Topology } from "@/lib/terrain";

const TOPOLOGY: Topology = {
  zones: [{ id: "lan", label: "LAN", hosts: ["ws1"] }],
  hosts: [{ id: "ws1", role: "workstation", zone: "lan", addresses: ["10.0.0.11"] }],
} as unknown as Topology;

const EPISODE: Episode = {
  scenario: "R3-pivot",
  defense: "reference",
  terrain: "synthetic",
  level: "recruit",
  duration_s: 4,
  t0: 0,
  events: [{ ts: 1, type: "scan", src: "10.0.0.9", host: "attacker" }],
  groundtruth: [],
  measures: {},
} as unknown as Episode;

describe("Replay speed controls", () => {
  it("offers speeds with 1× active by default", () => {
    const { getByRole } = render(<Replay episode={EPISODE} topology={TOPOLOGY} />);
    expect(getByRole("button", { name: "1×" }).getAttribute("aria-pressed")).toBe("true");
    expect(getByRole("button", { name: "4×" }).getAttribute("aria-pressed")).toBe("false");
  });

  it("selects another speed on click", () => {
    const { getByRole } = render(<Replay episode={EPISODE} topology={TOPOLOGY} />);
    fireEvent.click(getByRole("button", { name: "4×" }));
    expect(getByRole("button", { name: "4×" }).getAttribute("aria-pressed")).toBe("true");
    expect(getByRole("button", { name: "1×" }).getAttribute("aria-pressed")).toBe("false");
  });
});
