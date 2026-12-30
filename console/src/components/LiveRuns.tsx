"use client";

import { type RunsFetcher, useHqRuns } from "@/lib/live";

export interface LiveRunsProps {
  url: string;
  onFollow: (runId: string) => void;
  activeId?: string;
  /** Test seam: inject a runs fetcher. */
  fetcher?: RunsFetcher;
}

/**
 * The live run picker (ARM-46): poll hq for the runs it knows and list them, each one followable on
 * the map. Shows runs hq is executing right now, not only the committed episodes — so a run the bench
 * is emitting appears here the moment it starts.
 */
export function LiveRuns({ url, onFollow, activeId, fetcher }: LiveRunsProps) {
  const { runs, ok } = useHqRuns(url, fetcher ? { fetcher } : undefined);

  return (
    <div className="hq-runs" data-ok={ok}>
      <span className="hq-runs-title">Runs en direct (hq)</span>
      {!ok && <span className="muted-cell">hq hors ligne</span>}
      {ok && runs.length === 0 && (
        <span className="muted-cell">aucun run — lancez `bench emit`</span>
      )}
      <ul className="hq-run-list">
        {runs.map((r) => (
          <li key={r.id} data-run={r.id} className={r.id === activeId ? "on" : ""}>
            <button type="button" onClick={() => onFollow(r.id)} aria-pressed={r.id === activeId}>
              <span className="hq-run-name">
                {r.scenario} · {r.defense}
              </span>
              <span className={`live-badge live-${r.status === "running" ? "live" : "ended"}`}>
                {r.status === "running" ? "● en cours" : "terminé"}
              </span>
              <span className="muted-cell">{r.events} évts</span>
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
