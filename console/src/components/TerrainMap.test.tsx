import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { TerrainMap } from "@/components/TerrainMap";
import type { Topology } from "@/lib/terrain";

// A small terrain that still covers every rendering concern: three zones, the attacker,
// a workstation (guard + patrol), a decoy (tarpit) and the treasure (guard).
const fixture: Topology = {
  lab_network: "10.66.0.0/16",
  zones: { dmz: "10.66.1.0/24", office: "10.66.2.0/24", vault: "10.66.3.0/24" },
  ports: { auth: 2222, db: 5432, web: 8080, tarpit: 2323, sensors: [21, 23, 445, 3389] },
  hosts: {
    attacker: { role: "attacker", addresses: { dmz: "10.66.1.66", office: "10.66.2.66" } },
    ws2: { role: "workstation", addresses: { office: "10.66.2.22", vault: "10.66.3.22" } },
    backup: { role: "decoy", addresses: { office: "10.66.2.50" } },
    db: { role: "treasure", addresses: { vault: "10.66.3.30" } },
  },
};

describe("TerrainMap", () => {
  it("shows every zone and every host", () => {
    const { container } = render(<TerrainMap topology={fixture} />);
    for (const zone of Object.keys(fixture.zones)) {
      expect(container.querySelector(`[data-zone="${zone}"]`)).not.toBeNull();
    }
    for (const name of Object.keys(fixture.hosts)) {
      expect(container.querySelector(`[data-host="${name}"]`)).not.toBeNull();
    }
  });

  it("marks the attacker distinctly", () => {
    const { container } = render(<TerrainMap topology={fixture} />);
    expect(container.querySelector('[data-role="attacker"]')).not.toBeNull();
  });

  it("annotates the army sidecars each host carries", () => {
    const { container } = render(<TerrainMap topology={fixture} />);
    const ws = container.querySelector('[data-host="ws2"]');
    expect(ws?.getAttribute("data-sidecars")).toContain("guard");
    expect(ws?.getAttribute("data-sidecars")).toContain("patrol");
    const decoy = container.querySelector('[data-host="backup"]');
    expect(decoy?.getAttribute("data-sidecars")).toContain("tarpit");
    const treasure = container.querySelector('[data-host="db"]');
    expect(treasure?.getAttribute("data-sidecars")).toContain("guard");
  });

  it("is sealed: it renders no external URL", () => {
    const { container } = render(<TerrainMap topology={fixture} />);
    expect(container.innerHTML).not.toContain("http://");
    expect(container.innerHTML).not.toContain("https://");
  });

  it("paints a replay overlay: compromised, isolated and normal", () => {
    const { container } = render(
      <TerrainMap
        topology={fixture}
        overlay={{ statusByHost: { ws2: "compromised", attacker: "isolated" }, alerted: ["backup"] }}
      />,
    );
    expect(container.querySelector('[data-host="ws2"]')?.getAttribute("data-status")).toBe(
      "compromised",
    );
    expect(container.querySelector('[data-host="attacker"]')?.getAttribute("data-status")).toBe(
      "isolated",
    );
    // a host with no overlay entry stays normal
    expect(container.querySelector('[data-host="db"]')?.getAttribute("data-status")).toBe("normal");
  });

  it("draws the attacker beam between two known hosts", () => {
    const { container } = render(
      <TerrainMap
        topology={fixture}
        overlay={{
          statusByHost: {},
          alerted: [],
          path: { from: "attacker", to: "ws2" },
        }}
      />,
    );
    const beam = container.querySelector(".attack-path");
    expect(beam?.getAttribute("data-from")).toBe("attacker");
    expect(beam?.getAttribute("data-to")).toBe("ws2");
    expect(container.querySelector(".attack-path .beam")).not.toBeNull();
  });

  it("draws no beam when a path endpoint is unknown", () => {
    const { container } = render(
      <TerrainMap
        topology={fixture}
        overlay={{ statusByHost: {}, alerted: [], path: { from: "attacker", to: "ghost" } }}
      />,
    );
    expect(container.querySelector(".attack-path")).toBeNull();
  });
});
