"use client";

import { type SummaryFetcher, useHqSummary } from "@/lib/live";

export interface RunRollupProps {
  url: string;
  runId: string;
  /** Test seam: inject a summary fetcher. */
  fetcher?: SummaryFetcher;
}

/**
 * The général's verdict on a finished run, read from its outcome measures. Each is binary
 * (threshold 0.5) and judged from the defender's side: did we hold the crown jewels, did we
 * see the intruder, did we contain the move. Only measures the run actually carries are shown.
 */
const VERDICTS: { key: string; held: string; lost: string; goodHeld: boolean }[] = [
  { key: "treasure_intact", held: "Trésor tenu", lost: "Trésor pris", goodHeld: true },
  { key: "detected", held: "Intrus repéré", lost: "Passé inaperçu", goodHeld: true },
  { key: "isolated_before_move", held: "Isolé à temps", lost: "Rebond libre", goodHeld: true },
];

function Verdict({ measures }: { measures: Record<string, number> }) {
  const chips = VERDICTS.filter((v) => v.key in measures).map((v) => {
    const held = measures[v.key] >= 0.5;
    const good = held === v.goodHeld;
    return (
      <li key={v.key} data-verdict={v.key} data-good={good}>
        <span className="rollup-verdict-dot" />
        {held ? v.held : v.lost}
      </li>
    );
  });
  if (chips.length === 0) return null;
  return (
    <section className="rollup-verdict">
      <h4>Verdict</h4>
      <ul>{chips}</ul>
    </section>
  );
}

/** A labelled bar row, widths relative to the largest count so the shape reads at a glance. */
function Bars({ counts, max }: { counts: Record<string, number>; max: number }) {
  const rows = Object.entries(counts).sort((a, b) => b[1] - a[1]);
  return (
    <ul className="rollup-bars">
      {rows.map(([label, n]) => (
        <li key={label} data-bar={label}>
          <span className="rollup-label">{label}</span>
          <span className="rollup-track">
            <span className="rollup-fill" style={{ width: `${max ? (n / max) * 100 : 0}%` }} />
          </span>
          <span className="rollup-count">{n}</span>
        </li>
      ))}
    </ul>
  );
}

/**
 * The général's command view (ARM-56): the roll-up of the followed run from hq's /summary —
 * the events broken down by type and by host, so the shape of a run reads at a glance without
 * scrolling the stream. Polls alongside the live map; when hq is unreachable it stays quiet.
 */
export function RunRollup({ url, runId, fetcher }: RunRollupProps) {
  const { summary, ok } = useHqSummary(url, runId, fetcher ? { fetcher } : undefined);
  if (!ok || !summary) return null;

  const maxType = Math.max(0, ...Object.values(summary.byType));
  const maxHost = Math.max(0, ...Object.values(summary.byHost));

  return (
    <div className="rollup" data-run={summary.id}>
      <span className="rollup-title">Vue du général — récapitulatif</span>
      <span className="rollup-sub">
        {summary.events} événements · {summary.scenario} · {summary.defense}
      </span>
      {summary.measures && <Verdict measures={summary.measures} />}
      <div className="rollup-cols">
        <section>
          <h4>Par type</h4>
          <Bars counts={summary.byType} max={maxType} />
        </section>
        <section>
          <h4>Par machine</h4>
          <Bars counts={summary.byHost} max={maxHost} />
        </section>
      </div>
    </div>
  );
}
