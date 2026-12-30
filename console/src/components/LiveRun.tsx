"use client";

import { useMemo } from "react";

import { TerrainMap } from "@/components/TerrainMap";
import { classify, type LiveSourceFactory, type LiveStatus, useLiveRun } from "@/lib/live";
import { addressIndex, describeEvent, eventsUpTo, resolveHost, stateAt } from "@/lib/replay";
import type { Topology } from "@/lib/terrain";

export interface LiveRunProps {
  url: string;
  runId: string;
  topology: Topology;
  /** Test seam: inject a fake EventSource factory. */
  factory?: LiveSourceFactory;
}

const STATUS_LABEL: Record<LiveStatus, string> = {
  connecting: "connexion…",
  live: "● en direct",
  ended: "terminé",
  error: "hors ligne",
};

/**
 * The terrain driven live by hq (ARM-45): subscribe to a run's SSE stream and paint the map from
 * the events as they arrive — the same stateAt logic the captured replay uses, so a live run and
 * its replay look identical. When hq is unreachable the status shows it and the map simply stays at
 * rest; the captured replay remains the offline view.
 */
export function LiveRun({ url, runId, topology, factory }: LiveRunProps) {
  const { records, status } = useLiveRun(url, runId, factory);
  const timeline = useMemo(() => classify(records), [records]);
  const index = useMemo(() => addressIndex(topology), [topology]);

  const all = [...timeline.events, ...timeline.groundtruth];
  const latest = all.length ? Math.max(...all.map((r) => r.ts ?? 0)) - timeline.t0 : 0;

  const state = stateAt(timeline, topology, latest);
  const log = eventsUpTo(timeline, latest);

  const ev = state.lastEvent;
  const from = ev ? resolveHost(topology, index, ev.src) : undefined;
  const to = ev ? (ev.target_host ?? ev.host) : undefined;
  const path = from && to && to !== "defender" && from !== to ? { from, to } : null;

  return (
    <div className="liverun" data-status={status}>
      <div className="live-head">
        <span className={`live-badge live-${status}`}>{STATUS_LABEL[status]}</span>
        <span className="live-run">{runId}</span>
        <span className="muted-cell">{timeline.events.length} événements</span>
      </div>

      <TerrainMap
        topology={topology}
        overlay={{ statusByHost: state.statusByHost, alerted: state.alerted, path }}
      />

      <ol className="log">
        {log.map((e, i) => (
          <li key={`${e.ts}-${i}`} data-type={e.type} className={e.host === "defender" ? "def" : ""}>
            <span className="when">{(e.ts - timeline.t0).toFixed(1)}s</span>
            <span className="what">{describeEvent(topology, index, e)}</span>
          </li>
        ))}
      </ol>
    </div>
  );
}
