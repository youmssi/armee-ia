// The terrain model and its map layout — pure, so it is tested without a browser and renders
// the same on the server and the client. Mirrors bench/console.py (the generated static map),
// now as the console app's live React view. The one source of truth is lab/shared/topology.json;
// loadTopology() reads and validates it.

import { z } from "zod";

export const HostSchema = z.object({
  role: z.string(),
  addresses: z.record(z.string(), z.string()),
});

export const TopologySchema = z.object({
  lab_network: z.string(),
  zones: z.record(z.string(), z.string()),
  ports: z.object({
    auth: z.number(),
    db: z.number(),
    web: z.number(),
    tarpit: z.number(),
    sensors: z.array(z.number()),
  }),
  hosts: z.record(z.string(), HostSchema),
});

export type Host = z.infer<typeof HostSchema>;
export type Topology = z.infer<typeof TopologySchema>;

// The zones left to right as the attacker travels: the outside, the floor, the vault.
export const ZONE_ORDER = ["dmz", "office", "vault"] as const;
export const ZONE_LABEL: Record<string, string> = {
  dmz: "DMZ · l'extérieur",
  office: "Bureau",
  vault: "Coffre",
};
export const ZONE_TINT: Record<string, string> = {
  dmz: "#1b2a4a",
  office: "#122a2a",
  vault: "#2a2312",
};

export interface RoleSpec {
  color: string;
  r: number;
  label: string;
}

// Role → how a node reads at a glance (colour, radius, French label).
export const ROLE: Record<string, RoleSpec> = {
  attacker: { color: "#ff5468", r: 30, label: "attaquant" },
  treasure: { color: "#f5c542", r: 34, label: "trésor" },
  decoy: { color: "#b57edc", r: 26, label: "leurre" },
  workstation: { color: "#5bd1e6", r: 26, label: "poste" },
  web: { color: "#4fd1a1", r: 26, label: "web" },
  users: { color: "#8ab4ff", r: 26, label: "utilisateurs" },
};

export const ROLE_FALLBACK: RoleSpec = { color: "#9aa7bd", r: 24, label: "?" };

export function roleSpec(role: string): RoleSpec {
  return ROLE[role] ?? { ...ROLE_FALLBACK, label: role };
}

export const MAP_W = 1040;
export const MAP_H = 680;

/** The army's sidecars a host carries, from its role (ARM-7/9/11/13). */
export function sidecarsFor(role: string): string[] {
  const cars: string[] = [];
  if (role === "treasure" || role === "workstation") cars.push("guard");
  if (role === "workstation") cars.push("patrol");
  if (role === "decoy") cars.push("tarpit");
  return cars;
}

/** A host lives in the first zone it is addressed on (topology insertion order). */
export function homeZone(host: Host): string {
  return Object.keys(host.addresses)[0];
}

export interface Point {
  x: number;
  y: number;
}

/** Place each host in its home zone's column, stacked and centred vertically. */
export function computePositions(hosts: Topology["hosts"]): Record<string, Point> {
  const cols: Record<string, number> = {};
  ZONE_ORDER.forEach((z, i) => (cols[z] = i));
  const byZone: Record<string, string[]> = {};
  for (const [name, host] of Object.entries(hosts)) {
    const zone = homeZone(host);
    (byZone[zone] ??= []).push(name);
  }
  const pos: Record<string, Point> = {};
  const top = 220;
  const bottom = 600;
  for (const [zone, names] of Object.entries(byZone)) {
    const x = 190 + (cols[zone] ?? ZONE_ORDER.length) * 330;
    const n = names.length;
    const step = (bottom - top) / Math.max(n - 1, 1);
    names.sort();
    names.forEach((name, row) => {
      const y = n > 1 ? top + step * row : (top + bottom) / 2;
      pos[name] = { x, y };
    });
  }
  return pos;
}

export interface Link {
  a: string;
  b: string;
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  hostile: boolean;
}

/** A faint line between every pair of hosts that share a zone; hostile if the attacker is one end. */
export function computeLinks(hosts: Topology["hosts"], pos: Record<string, Point>): Link[] {
  const names = Object.keys(hosts);
  const links: Link[] = [];
  for (let i = 0; i < names.length; i++) {
    const a = names[i];
    const za = new Set(Object.keys(hosts[a].addresses));
    for (let j = i + 1; j < names.length; j++) {
      const b = names[j];
      const shares = Object.keys(hosts[b].addresses).some((z) => za.has(z));
      if (!shares) continue;
      const hostile = hosts[a].role === "attacker" || hosts[b].role === "attacker";
      links.push({
        a,
        b,
        x1: pos[a].x,
        y1: pos[a].y,
        x2: pos[b].x,
        y2: pos[b].y,
        hostile,
      });
    }
  }
  return links;
}

export interface Star {
  cx: number;
  cy: number;
  r: number;
  o: number;
}

function mulberry32(seed: number): () => number {
  let a = seed;
  return function () {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Deterministic starfield, so the server and the client render identically (no hydration drift). */
export function stars(seed = 42, count = 140): Star[] {
  const rng = mulberry32(seed);
  const out: Star[] = [];
  for (let i = 0; i < count; i++) {
    out.push({
      cx: rng() * MAP_W,
      cy: rng() * MAP_H,
      r: 0.3 + rng() * 1.1,
      o: 0.05 + rng() * 0.45,
    });
  }
  return out;
}
