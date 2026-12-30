"use client";

import { type FleetFetcher, useHqFleet } from "@/lib/live";

export interface FleetRollupProps {
  url: string;
  /** Test seam: inject a fleet fetcher. */
  fetcher?: FleetFetcher;
}

function Chips({ counts }: { counts: Record<string, number> }) {
  const rows = Object.entries(counts).sort((a, b) => b[1] - a[1]);
  return (
    <span className="fleet-chips">
      {rows.map(([label, n]) => (
        <span className="fleet-chip" key={label} data-chip={label}>
          {label}
          <b>{n}</b>
        </span>
      ))}
    </span>
  );
}

/**
 * The général over the whole battlefield (ARM-57): hq's fleet roll-up (GET /v1/summary) —
 * how many runs, how many still live, the total events, and the runs by scenario and by
 * defense. Shown above the live map while hq is reachable; quiet when it is not or has no runs.
 */
export function FleetRollup({ url, fetcher }: FleetRollupProps) {
  const { fleet, ok } = useHqFleet(url, fetcher ? { fetcher } : undefined);
  if (!ok || !fleet || fleet.runs === 0) return null;

  return (
    <div className="fleet" data-runs={fleet.runs}>
      <span className="fleet-title">Vue du général — le champ de bataille</span>
      <div className="fleet-stats">
        <span className="fleet-stat">
          <b data-stat="runs">{fleet.runs}</b> runs
        </span>
        <span className="fleet-stat">
          <b data-stat="running">{fleet.running}</b> en cours
        </span>
        <span className="fleet-stat">
          <b data-stat="done">{fleet.done}</b> terminés
        </span>
        <span className="fleet-stat">
          <b data-stat="events">{fleet.events}</b> événements
        </span>
      </div>
      <div className="fleet-breakdowns">
        <span className="fleet-row">
          <span className="fleet-lead">par scénario</span>
          <Chips counts={fleet.byScenario} />
        </span>
        <span className="fleet-row">
          <span className="fleet-lead">par défense</span>
          <Chips counts={fleet.byDefense} />
        </span>
      </div>
    </div>
  );
}
