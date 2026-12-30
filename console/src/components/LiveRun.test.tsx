import { act, render } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { LiveRun } from "@/components/LiveRun";
import type { LiveSource } from "@/lib/live";
import type { Topology } from "@/lib/terrain";

const TOPOLOGY: Topology = {
  lab_network: "10.66.0.0/16",
  zones: { dmz: "10.66.1.0/24", office: "10.66.2.0/24", vault: "10.66.3.0/24" },
  ports: { auth: 2222, db: 5432, web: 8080, tarpit: 2323, sensors: [21, 23] },
  hosts: {
    attacker: { role: "attacker", addresses: { dmz: "10.66.1.66", office: "10.66.2.66" } },
    ws2: { role: "workstation", addresses: { office: "10.66.2.22", vault: "10.66.3.22" } },
    db: { role: "treasure", addresses: { vault: "10.66.3.30" } },
  },
};

function makeSource(): { src: LiveSource; fire: (r: object) => void; open: () => void } {
  let onMsg: (d: string) => void = () => {};
  let onOpen: () => void = () => {};
  const src: LiveSource = {
    onMessage: (cb) => {
      onMsg = cb;
    },
    onEnd: () => {},
    onError: () => {},
    onOpen: (cb) => {
      onOpen = cb;
    },
    close: () => {},
  };
  return { src, fire: (r) => onMsg(JSON.stringify(r)), open: () => onOpen() };
}

describe("LiveRun", () => {
  it("paints the map from the streamed records and shows it is live", () => {
    const { src, fire, open } = makeSource();
    const factory = () => src;
    const { container } = render(
      <LiveRun url="http://hq" runId="reference-R3-pivot" topology={TOPOLOGY} factory={factory} />,
    );

    act(() => open());
    expect(container.querySelector(".live-badge")?.textContent).toContain("en direct");

    // the attacker takes ws2 (ground truth), and probes it from the attacker node (telemetry)
    act(() => {
      fire({ ts: 10, type: "port_probe", src: "10.66.2.66", host: "ws2" });
      fire({ ts: 10.5, type: "attack_step", ok: true, phase: "lateral_movement", target: "ws2" });
    });

    expect(container.querySelector('[data-host="ws2"]')?.getAttribute("data-status")).toBe(
      "compromised",
    );
    // the last telemetry event drives the attacker beam attacker -> ws2
    const beam = container.querySelector(".attack-path");
    expect(beam?.getAttribute("data-to")).toBe("ws2");
  });
});
