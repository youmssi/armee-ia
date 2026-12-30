import { TerrainMap } from "@/components/TerrainMap";
import { loadTopology } from "@/lib/loadTopology";
import { ROLE } from "@/lib/terrain";

const LEGEND_ROLES = ["attacker", "treasure", "decoy", "workstation", "web", "users"] as const;

export default async function Home() {
  const topology = await loadTopology();
  return (
    <main className="wrap">
      <header>
        <h1>Armée IA — carte du terrain</h1>
        <p>
          Les zones, les machines et les agents de l&apos;armée, reliés comme des points dans une
          galaxie. Rendu depuis la topologie (source unique).
        </p>
      </header>

      <TerrainMap topology={topology} />

      <div className="legend">
        <div className="lrow">
          {LEGEND_ROLES.map((role) => (
            <span className="li" key={role}>
              <i style={{ background: ROLE[role].color }} />
              {ROLE[role].label}
            </span>
          ))}
        </div>
        <div className="lrow dim">
          agents (sidecars) :
          <span className="li">
            <i className="ring" />
            garde
          </span>
          <span className="li">
            <i className="ring" />
            patrouille
          </span>
          <span className="li">
            <i className="ring" />
            tarpit
          </span>
        </div>
      </div>
    </main>
  );
}
