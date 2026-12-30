"use client";

import { useState } from "react";

import { Replay } from "@/components/Replay";
import { TerrainMap } from "@/components/TerrainMap";
import { type Episode, episodeId } from "@/lib/episode";
import type { Topology } from "@/lib/terrain";

export interface LiveMapProps {
  topology: Topology;
  episodes: Episode[];
}

/**
 * The home map, made live (ARM-36): the terrain sits at rest until you pick a captured run, then the
 * same map replays that episode in place — hosts turning compromised, contained and alerted on the
 * galaxy itself. Delivers the page's promise to open an episode and replay it on the map.
 */
export function LiveMap({ topology, episodes }: LiveMapProps) {
  const [selId, setSelId] = useState<string>("");
  const selected = selId ? (episodes.find((ep) => episodeId(ep) === selId) ?? null) : null;

  return (
    <div className="livemap">
      <div className="livemap-bar">
        <label htmlFor="replay-pick">Rejouer sur la carte :</label>
        <select
          id="replay-pick"
          value={selId}
          onChange={(e) => setSelId(e.target.value)}
          aria-label="Choisir un épisode à rejouer"
        >
          <option value="">— la carte au repos —</option>
          {episodes.map((ep) => (
            <option key={episodeId(ep)} value={episodeId(ep)}>
              {ep.scenario} · {ep.defense} · {ep.terrain === "real" ? "réel" : "synthétique"}
            </option>
          ))}
        </select>
        {selected && (
          <button type="button" className="flt" onClick={() => setSelId("")}>
            retour à la carte
          </button>
        )}
      </div>

      {selected ? (
        <Replay key={episodeId(selected)} episode={selected} topology={topology} />
      ) : (
        <TerrainMap topology={topology} />
      )}
    </div>
  );
}
