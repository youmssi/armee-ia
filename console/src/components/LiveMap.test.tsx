import { fireEvent, render, waitFor } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { LiveMap } from "@/components/LiveMap";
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

describe("LiveMap", () => {
  it("shows the resting map and no replay controls by default", () => {
    const { container, queryByText } = render(<LiveMap topology={TOPOLOGY} episodes={[EPISODE]} />);
    expect(container.querySelector("svg[aria-label='carte du terrain']")).not.toBeNull();
    expect(queryByText("▶ Lire")).toBeNull();
    expect(container.querySelector(".replay")).toBeNull();
  });

  it("replays the chosen episode on the map, then returns to rest", () => {
    const { container, getByLabelText, getByText, queryByText } = render(
      <LiveMap topology={TOPOLOGY} episodes={[EPISODE]} />,
    );
    fireEvent.change(getByLabelText("Choisir un épisode à rejouer"), {
      target: { value: "reference-R3-pivot" },
    });
    // the replay is now mounted (its play control appears)
    expect(container.querySelector(".replay")).not.toBeNull();
    expect(getByText("▶ Lire")).toBeTruthy();

    fireEvent.click(getByText("retour à la carte"));
    expect(container.querySelector(".replay")).toBeNull();
    expect(queryByText("▶ Lire")).toBeNull();
  });

  it("shows the live run picker only when hq is configured", () => {
    const { queryByText, rerender } = render(<LiveMap topology={TOPOLOGY} episodes={[EPISODE]} />);
    expect(queryByText("Runs en direct (hq)")).toBeNull();

    rerender(
      <LiveMap
        topology={TOPOLOGY}
        episodes={[EPISODE]}
        hqUrl="http://hq:8081"
        runsFetcher={async () => []}
      />,
    );
    expect(queryByText("Runs en direct (hq)")).not.toBeNull();
  });

  it("follows a run picked from the hq list, then leaves the live view", async () => {
    const fetcher = async () => [
      { id: "none-R3-pivot", scenario: "R3-pivot", defense: "none", status: "running", events: 3 },
    ];
    const { container, getByText } = render(
      <LiveMap
        topology={TOPOLOGY}
        episodes={[EPISODE]}
        hqUrl="http://hq:8081"
        runsFetcher={fetcher}
      />,
    );
    await waitFor(() => expect(getByText("R3-pivot · none")).toBeTruthy());

    fireEvent.click(getByText("R3-pivot · none"));
    expect(container.querySelector(".liverun")).not.toBeNull();

    fireEvent.click(getByText("quitter le direct"));
    expect(container.querySelector(".liverun")).toBeNull();
  });
});
