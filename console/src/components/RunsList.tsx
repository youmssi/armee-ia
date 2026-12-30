import Link from "next/link";

import { attackSucceeded, type Episode, episodeId, wasDetected } from "@/lib/episode";

export interface RunsListProps {
  episodes: Episode[];
}

/**
 * The runs captured from the bench, each as an episode. For now a table of outcomes; a later
 * story opens one and replays it over the terrain map (the attack and the defence lighting up).
 */
export function RunsList({ episodes }: RunsListProps) {
  if (episodes.length === 0) {
    return (
      <p className="muted">
        Aucun épisode capturé. Générez-en avec <code>python -m bench episode</code>.
      </p>
    );
  }
  return (
    <table className="runs">
      <thead>
        <tr>
          <th>Scénario</th>
          <th>Terrain</th>
          <th>Niveau</th>
          <th>Défense</th>
          <th>Durée</th>
          <th>Détection</th>
          <th>Issue</th>
        </tr>
      </thead>
      <tbody>
        {episodes.map((ep) => {
          const held = !attackSucceeded(ep);
          return (
            <tr key={episodeId(ep)} data-run={episodeId(ep)}>
              <td>
                <Link href={`/runs/${episodeId(ep)}`}>{ep.scenario}</Link>
              </td>
              <td>
                <span className={ep.terrain === "real" ? "terrain-real" : "terrain-synth"}>
                  {ep.terrain === "real" ? "réel" : "synthétique"}
                </span>
              </td>
              <td>{ep.level}</td>
              <td>{ep.defense}</td>
              <td>{ep.duration_s.toFixed(1)} s</td>
              <td>{wasDetected(ep) ? "détecté" : "—"}</td>
              <td>
                <span className={held ? "ok" : "bad"}>{held ? "tenu" : "compromis"}</span>
              </td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}
