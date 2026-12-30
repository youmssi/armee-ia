"use client";

import { useState } from "react";

import { FleetRollup } from "@/components/FleetRollup";
import { LiveRun } from "@/components/LiveRun";
import { LiveRuns } from "@/components/LiveRuns";
import { Replay } from "@/components/Replay";
import { RunRollup } from "@/components/RunRollup";
import { TerrainMap } from "@/components/TerrainMap";
import { type Episode, episodeId } from "@/lib/episode";
import type { FleetFetcher, RunsFetcher, SummaryFetcher } from "@/lib/live";
import type { Topology } from "@/lib/terrain";

export interface LiveMapProps {
  topology: Topology;
  episodes: Episode[];
  /** hq base URL (NEXT_PUBLIC_HQ_URL). When set, the live run picker appears. */
  hqUrl?: string;
  /** Test seam: inject the runs fetcher for the picker. */
  runsFetcher?: RunsFetcher;
  /** Test seam: inject the summary fetcher for the roll-up. */
  summaryFetcher?: SummaryFetcher;
  /** Test seam: inject the fleet fetcher for the battlefield roll-up. */
  fleetFetcher?: FleetFetcher;
}

/**
 * The home map, made live. The terrain sits at rest until you pick a captured run to replay (ARM-36),
 * or — with hq configured (ARM-45/46) — follow a *live* run chosen from the picker, the map driven by
 * hq's event stream. The captured replay stays the offline view; the picker lists what hq runs now.
 */
export function LiveMap({
  topology,
  episodes,
  hqUrl,
  runsFetcher,
  summaryFetcher,
  fleetFetcher,
}: LiveMapProps) {
  const [selId, setSelId] = useState<string>("");
  const [liveRunId, setLiveRunId] = useState<string | null>(null);
  const selected = selId ? (episodes.find((ep) => episodeId(ep) === selId) ?? null) : null;

  return (
    <div className="livemap">
      {hqUrl && <FleetRollup url={hqUrl} fetcher={fleetFetcher} />}

      {hqUrl && (
        <LiveRuns
          url={hqUrl}
          activeId={liveRunId ?? undefined}
          onFollow={(id) => {
            setLiveRunId(id);
            setSelId("");
          }}
          fetcher={runsFetcher}
        />
      )}

      <div className="livemap-bar">
        <label htmlFor="replay-pick">Rejouer sur la carte :</label>
        <select
          id="replay-pick"
          value={selId}
          onChange={(e) => {
            setSelId(e.target.value);
            setLiveRunId(null);
          }}
          aria-label="Choisir un épisode à rejouer"
        >
          <option value="">— la carte au repos —</option>
          {episodes.map((ep) => (
            <option key={episodeId(ep)} value={episodeId(ep)}>
              {ep.scenario} · {ep.defense} · {ep.terrain === "real" ? "réel" : "synthétique"}
            </option>
          ))}
        </select>
        {liveRunId ? (
          <button type="button" className="flt" onClick={() => setLiveRunId(null)}>
            quitter le direct
          </button>
        ) : (
          selected && (
            <button type="button" className="flt" onClick={() => setSelId("")}>
              retour à la carte
            </button>
          )
        )}
      </div>

      {liveRunId && hqUrl ? (
        <>
          <LiveRun key={`live-${liveRunId}`} url={hqUrl} runId={liveRunId} topology={topology} />
          <RunRollup url={hqUrl} runId={liveRunId} fetcher={summaryFetcher} />
        </>
      ) : selected ? (
        <Replay key={episodeId(selected)} episode={selected} topology={topology} />
      ) : (
        <TerrainMap topology={topology} />
      )}
    </div>
  );
}
