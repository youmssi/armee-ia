// Replay state: given an episode and a moment t (seconds from the start), what does the terrain
// look like? Which hosts has the attacker taken, which has the defender contained, where has an
// alarm just sounded. Pure, so it is tested without a browser and drives the map deterministically.

import type { Episode } from "@/lib/episode";
import type { Topology } from "@/lib/terrain";

/** The slice of a run the state functions read — a captured episode or a live run. */
export type RunTimeline = Pick<Episode, "t0" | "events" | "groundtruth">;

export type HostStatus = "normal" | "compromised" | "isolated";

export interface ReplayState {
  /** Seconds from the start of the run. */
  t: number;
  /** The status to paint each host. */
  statusByHost: Record<string, HostStatus>;
  /** Hosts the defender has raised an alarm about so far (they pulse). */
  alerted: string[];
  /** The most recent event at or before t, for the caption and the log head. */
  lastEvent: Episode["events"][number] | null;
}

/** Map every address to its host name, so an event's src IP resolves to a node. */
export function addressIndex(topology: Topology): Record<string, string> {
  const index: Record<string, string> = {};
  for (const [name, host] of Object.entries(topology.hosts)) {
    for (const ip of Object.values(host.addresses)) index[ip] = name;
  }
  return index;
}

/** Resolve an event value (a host name already, or an IP) to a host name, or undefined. */
export function resolveHost(
  topology: Topology,
  index: Record<string, string>,
  value: string | null | undefined,
): string | undefined {
  if (!value) return undefined;
  if (value in topology.hosts) return value;
  return index[value];
}

const FOOTHOLD_PHASES = new Set(["initial_access", "lateral_movement"]);

export function stateAt(episode: RunTimeline, topology: Topology, t: number): ReplayState {
  const index = addressIndex(topology);
  const cut = episode.t0 + t;

  const compromised = new Set<string>();
  for (const g of episode.groundtruth) {
    if (g.ts <= cut && g.ok && g.target && g.phase && FOOTHOLD_PHASES.has(g.phase)) {
      compromised.add(g.target);
    }
  }

  const isolated = new Set<string>();
  const alerted = new Set<string>();
  for (const e of episode.events) {
    if (e.ts > cut || e.host !== "defender") continue;
    const who = resolveHost(topology, index, e.target_host ?? e.src);
    if (!who) continue;
    if (e.type === "isolation") isolated.add(who);
    if (e.type === "detection") alerted.add(who);
  }

  const statusByHost: Record<string, HostStatus> = {};
  for (const name of Object.keys(topology.hosts)) {
    statusByHost[name] = isolated.has(name)
      ? "isolated"
      : compromised.has(name)
        ? "compromised"
        : "normal";
  }

  let lastEvent: Episode["events"][number] | null = null;
  for (const e of episode.events) {
    if (e.ts <= cut) lastEvent = e;
    else break;
  }

  return { t, statusByHost, alerted: [...alerted], lastEvent };
}

/** A one-line description of an event for the caption and the log, shared by the
 * captured replay and the live view. */
export function describeEvent(
  topology: Topology,
  index: Record<string, string>,
  event: Episode["events"][number],
): string {
  const from = resolveHost(topology, index, event.src) ?? event.src;
  const to = event.target_host ?? undefined;
  const arrow = from && to ? `${from} → ${to}` : (from ?? "");
  const rule = event.rule ? ` · ${event.rule}` : "";
  return `${event.type}${arrow ? ` (${arrow})` : ""}${rule}`;
}

/** The events at or before t, newest first, for the log panel. */
export function eventsUpTo(
  episode: Pick<Episode, "t0" | "events">,
  t: number,
  limit = 40,
): Episode["events"] {
  const cut = episode.t0 + t;
  const seen = episode.events.filter((e) => e.ts <= cut);
  return seen.slice(-limit).reverse();
}
