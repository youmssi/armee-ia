import { describe, expect, it } from "vitest";

import type { Episode } from "@/lib/episode";
import { eventsUpTo, stateAt } from "@/lib/replay";
import type { Topology } from "@/lib/terrain";

const topology: Topology = {
  lab_network: "10.66.0.0/16",
  zones: { dmz: "10.66.1.0/24", office: "10.66.2.0/24", vault: "10.66.3.0/24" },
  ports: { auth: 2222, db: 5432, web: 8080, tarpit: 2323, sensors: [21, 23, 445, 3389] },
  hosts: {
    attacker: { role: "attacker", addresses: { office: "10.66.2.66" } },
    ws2: { role: "workstation", addresses: { office: "10.66.2.22", vault: "10.66.3.22" } },
    db: { role: "treasure", addresses: { vault: "10.66.3.30" } },
  },
};

const episode: Episode = {
  scenario: "R3-pivot",
  level: "recruit",
  defense: "reference",
  terrain: "synthetic",
  seed: 1,
  t0: 100,
  duration_s: 10,
  groundtruth: [
    { ts: 102, phase: "initial_access", target: "ws2", ok: true },
    { ts: 108, phase: "lateral_movement", target: "db", ok: false },
  ],
  events: [
    { ts: 103, type: "detection", host: "defender", src: "10.66.2.66", rule: "decoy" },
    { ts: 104, type: "isolation", host: "defender", src: "10.66.2.66" },
  ],
  measures: { detected: 1, attack_succeeded: 0 },
  generated: "2026-12-30T00:00:00+00:00",
};

describe("stateAt", () => {
  it("shows a quiet terrain at t=0", () => {
    const s = stateAt(episode, topology, 0);
    expect(s.statusByHost.ws2).toBe("normal");
    expect(s.alerted).toEqual([]);
    expect(s.lastEvent).toBeNull();
  });

  it("marks a host compromised once the attacker has taken it", () => {
    // initial_access on ws2 lands at ts 102 = t0 + 2.
    expect(stateAt(episode, topology, 1).statusByHost.ws2).toBe("normal");
    expect(stateAt(episode, topology, 2).statusByHost.ws2).toBe("compromised");
  });

  it("raises an alarm, then contains, resolving the attacker IP to its node", () => {
    const afterDetect = stateAt(episode, topology, 3);
    expect(afterDetect.alerted).toContain("attacker");
    const afterIsolate = stateAt(episode, topology, 4);
    expect(afterIsolate.statusByHost.attacker).toBe("isolated");
  });

  it("does not count a failed foothold as compromised", () => {
    // lateral_movement to db failed (ok:false), so db stays normal even at the end.
    expect(stateAt(episode, topology, 10).statusByHost.db).toBe("normal");
  });
});

describe("eventsUpTo", () => {
  it("returns events through t, newest first", () => {
    expect(eventsUpTo(episode, 2).map((e) => e.type)).toEqual([]);
    expect(eventsUpTo(episode, 4).map((e) => e.type)).toEqual(["isolation", "detection"]);
  });
});
