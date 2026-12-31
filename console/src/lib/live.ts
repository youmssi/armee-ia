"use client";

// Consuming hq's live run stream (ADR-025): open an SSE connection, accumulate the
// records as they arrive, and split them back into the telemetry events and the
// ground truth so the same stateAt logic the replay uses drives the live map. The
// EventSource is behind a small factory so the hook is tested without a browser.

import { useEffect, useState } from "react";

import type { EpisodeEvent, GroundTruth } from "@/lib/episode";
import type { RunTimeline } from "@/lib/replay";

export type LiveStatus = "connecting" | "live" | "ended" | "error";

/** A run hq knows about, from GET /v1/runs — mirrors hq's RunInfo. */
export interface RunInfo {
  id: string;
  scenario: string;
  defense: string;
  status: string;
  events: number;
}

export type RunsFetcher = (url: string) => Promise<RunInfo[]>;

/** The default fetcher for the run listing, over hq's HTTP API. */
export const defaultRunsFetcher: RunsFetcher = async (url) => {
  const res = await fetch(`${url.replace(/\/$/, "")}/v1/runs`);
  if (!res.ok) throw new Error(`hq ${res.status}`);
  return (await res.json()) as RunInfo[];
};

/** Poll hq for the runs it knows. Returns the list and whether hq is reachable. The
 * fetcher is injectable so the picker is tested without a network. */
export function useHqRuns(
  url: string | null,
  opts?: { intervalMs?: number; fetcher?: RunsFetcher },
): { runs: RunInfo[]; ok: boolean } {
  const intervalMs = opts?.intervalMs ?? 2000;
  const fetcher = opts?.fetcher ?? defaultRunsFetcher;
  const [runs, setRuns] = useState<RunInfo[]>([]);
  const [ok, setOk] = useState(false);

  useEffect(() => {
    if (!url) return;
    let alive = true;
    const tick = async () => {
      try {
        const list = await fetcher(url);
        if (alive) {
          setRuns(list);
          setOk(true);
        }
      } catch {
        if (alive) setOk(false);
      }
    };
    void tick();
    const handle = setInterval(() => void tick(), intervalMs);
    return () => {
      alive = false;
      clearInterval(handle);
    };
  }, [url, intervalMs, fetcher]);

  return { runs, ok };
}

/** The général's roll-up of a run, from GET /v1/runs/{id}/summary — mirrors hq's RunSummary. */
export interface RunSummary extends RunInfo {
  byType: Record<string, number>;
  byHost: Record<string, number>;
  /** The run's outcome, present once it has finished (treasure_intact, detected, ...). */
  measures?: Record<string, number>;
}

export type SummaryFetcher = (url: string, runId: string) => Promise<RunSummary>;

/** The default fetcher for a run's summary, over hq's HTTP API. */
export const defaultSummaryFetcher: SummaryFetcher = async (url, runId) => {
  const base = url.replace(/\/$/, "");
  const res = await fetch(`${base}/v1/runs/${encodeURIComponent(runId)}/summary`);
  if (!res.ok) throw new Error(`hq ${res.status}`);
  return (await res.json()) as RunSummary;
};

/** Poll hq for one run's roll-up while it is selected. Returns the summary (or null) and
 * whether hq answered. A null runId means "nothing selected" — the hook does nothing. The
 * fetcher is injectable so the panel is tested without a network. */
export function useHqSummary(
  url: string | null,
  runId: string | null,
  opts?: { intervalMs?: number; fetcher?: SummaryFetcher },
): { summary: RunSummary | null; ok: boolean } {
  const intervalMs = opts?.intervalMs ?? 2000;
  const fetcher = opts?.fetcher ?? defaultSummaryFetcher;
  const [summary, setSummary] = useState<RunSummary | null>(null);
  const [ok, setOk] = useState(false);

  useEffect(() => {
    if (!url || !runId) return; // nothing selected — the inactive result is derived below
    let alive = true;
    const tick = async () => {
      try {
        const s = await fetcher(url, runId);
        if (alive) {
          setSummary(s);
          setOk(true);
        }
      } catch {
        if (alive) setOk(false);
      }
    };
    void tick();
    const handle = setInterval(() => void tick(), intervalMs);
    return () => {
      alive = false;
      clearInterval(handle);
    };
  }, [url, runId, intervalMs, fetcher]);

  // Derive the inactive state rather than resetting it synchronously in the effect, so a
  // deselect never shows a stale run's roll-up and the effect holds no cascading setState.
  const active = Boolean(url && runId);
  return { summary: active ? summary : null, ok: active ? ok : false };
}

/** The général's battlefield-wide roll-up, from GET /v1/summary — mirrors hq's FleetSummary. */
/** How many of the fleet's finished runs held one binary outcome, out of how many carried it. */
export interface Outcome {
  held: number;
  total: number;
}

export interface FleetSummary {
  runs: number;
  running: number;
  done: number;
  events: number;
  byScenario: Record<string, number>;
  byDefense: Record<string, number>;
  /** The battlefield verdict: finished-run tallies per binary measure (treasure_intact, ...). */
  outcomes?: Record<string, Outcome>;
  /** The finished runs by the intruder they faced (ARM-89): soldat, eclaireur. */
  byArchetype?: Record<string, number>;
}

export type FleetFetcher = (url: string) => Promise<FleetSummary>;

/** The default fetcher for the fleet roll-up, over hq's HTTP API. */
export const defaultFleetFetcher: FleetFetcher = async (url) => {
  const res = await fetch(`${url.replace(/\/$/, "")}/v1/summary`);
  if (!res.ok) throw new Error(`hq ${res.status}`);
  return (await res.json()) as FleetSummary;
};

/** Poll hq for the battlefield-wide roll-up. Returns it (or null) and whether hq answered.
 * The fetcher is injectable so the panel is tested without a network. */
export function useHqFleet(
  url: string | null,
  opts?: { intervalMs?: number; fetcher?: FleetFetcher },
): { fleet: FleetSummary | null; ok: boolean } {
  const intervalMs = opts?.intervalMs ?? 2000;
  const fetcher = opts?.fetcher ?? defaultFleetFetcher;
  const [fleet, setFleet] = useState<FleetSummary | null>(null);
  const [ok, setOk] = useState(false);

  useEffect(() => {
    if (!url) return;
    let alive = true;
    const tick = async () => {
      try {
        const f = await fetcher(url);
        if (alive) {
          setFleet(f);
          setOk(true);
        }
      } catch {
        if (alive) setOk(false);
      }
    };
    void tick();
    const handle = setInterval(() => void tick(), intervalMs);
    return () => {
      alive = false;
      clearInterval(handle);
    };
  }, [url, intervalMs, fetcher]);

  return { fleet, ok };
}

/** One proposal on the général's board, from GET /v1/command — mirrors hq's CommandProposal.
 * Unlike the snapshot's proposals, each carries an `id` hq decides against (ARM-82). */
export interface HqProposal {
  id: string;
  action: string;
  level: string;
  rationale: string;
  route: string;
  state: string;
  approver: string;
  scenario: string;
  tier: string;
  note?: string;
}

/** The général's board, from GET /v1/command — mirrors hq's CommandBoard. */
export interface HqCommandBoard {
  threshold: string;
  proposals: HqProposal[];
  autopilot: number;
  awaiting: number;
}

export type CommandFetcher = (url: string) => Promise<HqCommandBoard>;

/** The default fetcher for the live board, over hq's HTTP API. */
export const defaultCommandFetcher: CommandFetcher = async (url) => {
  const res = await fetch(`${url.replace(/\/$/, "")}/v1/command`);
  if (!res.ok) throw new Error(`hq ${res.status}`);
  return (await res.json()) as HqCommandBoard;
};

export type DecisionPoster = (
  url: string,
  id: string,
  decision: "approve" | "reject",
  approver: string,
  note?: string,
) => Promise<HqProposal>;

/** Record a human général's decision on an escalated proposal (ARM-82): POST to hq. */
export const defaultDecisionPoster: DecisionPoster = async (url, id, decision, approver, note) => {
  const base = url.replace(/\/$/, "");
  const res = await fetch(`${base}/v1/command/${encodeURIComponent(id)}/${decision}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ approver, note: note ?? "" }),
  });
  if (!res.ok) throw new Error(`hq ${res.status}`);
  return (await res.json()) as HqProposal;
};

/** Poll hq for the général's board. Returns it (or null) and whether hq answered. Bumping
 * `reloadKey` refetches at once, so a just-recorded decision shows without waiting a tick. The
 * fetcher is injectable so the desk is tested without a network. */
export function useHqCommand(
  url: string | null,
  opts?: { intervalMs?: number; fetcher?: CommandFetcher; reloadKey?: number },
): { board: HqCommandBoard | null; ok: boolean } {
  const intervalMs = opts?.intervalMs ?? 2000;
  const fetcher = opts?.fetcher ?? defaultCommandFetcher;
  const reloadKey = opts?.reloadKey ?? 0;
  const [board, setBoard] = useState<HqCommandBoard | null>(null);
  const [ok, setOk] = useState(false);

  useEffect(() => {
    if (!url) return;
    let alive = true;
    const tick = async () => {
      try {
        const b = await fetcher(url);
        if (alive) {
          setBoard(b);
          setOk(true);
        }
      } catch {
        if (alive) setOk(false);
      }
    };
    void tick();
    const handle = setInterval(() => void tick(), intervalMs);
    return () => {
      alive = false;
      clearInterval(handle);
    };
  }, [url, intervalMs, fetcher, reloadKey]);

  return { board, ok };
}

/** One streamed record — a telemetry event or an attack_step ground-truth row. */
export type RunRecord = Record<string, unknown> & { ts?: number; type?: string };

/** The minimal EventSource surface the hook needs, so tests can inject a fake. */
export interface LiveSource {
  onMessage(cb: (data: string) => void): void;
  onEnd(cb: () => void): void;
  onError(cb: () => void): void;
  onOpen(cb: () => void): void;
  close(): void;
}

export type LiveSourceFactory = (url: string) => LiveSource;

/** The default factory, wrapping the browser's EventSource. Outside a browser (SSR,
 * tests) it is a no-op, so the component mounts without a live connection. */
export const eventSourceFactory: LiveSourceFactory = (url) => {
  if (typeof EventSource === "undefined") {
    return { onMessage() {}, onEnd() {}, onError() {}, onOpen() {}, close() {} };
  }
  const es = new EventSource(url);
  return {
    onMessage: (cb) => {
      es.onmessage = (e) => cb((e as MessageEvent).data);
    },
    onEnd: (cb) => {
      es.addEventListener("end", () => cb());
    },
    onError: (cb) => {
      es.onerror = () => cb();
    },
    onOpen: (cb) => {
      es.onopen = () => cb();
    },
    close: () => es.close(),
  };
};

/** Split accumulated records into a run timeline: attack_step rows are ground truth,
 * everything else is telemetry. t0 is the earliest timestamp seen. */
export function classify(records: RunRecord[]): RunTimeline {
  const events: EpisodeEvent[] = [];
  const groundtruth: GroundTruth[] = [];
  let t0 = Infinity;
  for (const rec of records) {
    if (typeof rec.ts === "number" && rec.ts < t0) t0 = rec.ts;
    if (rec.type === "attack_step") groundtruth.push(rec as unknown as GroundTruth);
    else events.push(rec as unknown as EpisodeEvent);
  }
  return { t0: Number.isFinite(t0) ? t0 : 0, events, groundtruth };
}

function streamUrl(base: string, runId: string): string {
  return `${base.replace(/\/$/, "")}/v1/runs/${encodeURIComponent(runId)}/stream`;
}

/** Subscribe to a run's live stream. Returns the records so far and the connection
 * status. A null url means "no live source configured" — the hook does nothing. */
export function useLiveRun(
  url: string | null,
  runId: string,
  factory: LiveSourceFactory = eventSourceFactory,
): { records: RunRecord[]; status: LiveStatus } {
  const [records, setRecords] = useState<RunRecord[]>([]);
  const [status, setStatus] = useState<LiveStatus>("connecting");

  useEffect(() => {
    if (!url) return;
    // The component is remounted per run (LiveRun is keyed by run id), so state starts
    // fresh here — no synchronous reset needed; status/records flow from the source.
    const src = factory(streamUrl(url, runId));
    src.onOpen(() => setStatus((s) => (s === "connecting" ? "live" : s)));
    src.onMessage((data) => {
      try {
        const rec = JSON.parse(data) as RunRecord;
        setRecords((prev) => [...prev, rec]);
        setStatus((s) => (s === "ended" ? s : "live"));
      } catch {
        // ignore keep-alives or non-JSON frames
      }
    });
    src.onEnd(() => {
      setStatus("ended");
      src.close();
    });
    src.onError(() => setStatus((s) => (s === "ended" ? s : "error")));

    return () => src.close();
  }, [url, runId, factory]);

  return { records, status };
}
