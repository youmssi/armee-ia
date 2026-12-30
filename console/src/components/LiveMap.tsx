"use client";

import { useState } from "react";

import { LiveRun } from "@/components/LiveRun";
import { Replay } from "@/components/Replay";
import { TerrainMap } from "@/components/TerrainMap";
import { type Episode, episodeId } from "@/lib/episode";
import type { Topology } from "@/lib/terrain";

export interface LiveMapProps {
  topology: Topology;
  episodes: Episode[];
  /** hq base URL (NEXT_PUBLIC_HQ_URL). When set, a run can be followed live off hq. */
  hqUrl?: string;
}

/**
 * The home map, made live (ARM-36): the terrain sits at rest until you pick a captured run, then the
 * same map replays that episode in place. With hq configured (ARM-45) a run can instead be *followed
 * live* — the map driven by hq's event stream — while the captured replay stays the offline view.
 */
export function LiveMap({ topology, episodes, hqUrl }: LiveMapProps) {
  const [selId, setSelId] = useState<string>("");
  const [live, setLive] = useState(false);
  const selected = selId ? (episodes.find((ep) => episodeId(ep) === selId) ?? null) : null;

  return (
    <div className="livemap">
      <div className="livemap-bar">
        <label htmlFor="replay-pick">Rejouer sur la carte :</label>
        <select
          id="replay-pick"
          value={selId}
          onChange={(e) => {
            setSelId(e.target.value);
            setLive(false);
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
        {selected && hqUrl && (
          <button
            type="button"
            className="flt"
            aria-pressed={live}
            onClick={() => setLive((v) => !v)}
          >
            {live ? "rejouer capturé" : "suivre en direct (hq)"}
          </button>
        )}
        {selected && (
          <button
            type="button"
            className="flt"
            onClick={() => {
              setSelId("");
              setLive(false);
            }}
          >
            retour à la carte
          </button>
        )}
      </div>

      {selected ? (
        live && hqUrl ? (
          <LiveRun
            key={`live-${episodeId(selected)}`}
            url={hqUrl}
            runId={episodeId(selected)}
            topology={topology}
          />
        ) : (
          <Replay key={episodeId(selected)} episode={selected} topology={topology} />
        )
      ) : (
        <TerrainMap topology={topology} />
      )}
    </div>
  );
}
