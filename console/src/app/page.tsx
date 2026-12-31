import { ApprovalDesk } from "@/components/ApprovalDesk";
import { Competency } from "@/components/Competency";
import { FusionPicture } from "@/components/FusionPicture";
import { LiveMap } from "@/components/LiveMap";
import { RunsList } from "@/components/RunsList";
import { loadCompetency } from "@/lib/loadCompetency";
import { loadEpisodes } from "@/lib/loadEpisodes";
import { loadTopology } from "@/lib/loadTopology";
import { ROLE } from "@/lib/terrain";

const LEGEND_ROLES = ["attacker", "treasure", "decoy", "workstation", "web", "users"] as const;

export default async function Home() {
  const [topology, episodes, competency] = await Promise.all([
    loadTopology(),
    loadEpisodes(),
    loadCompetency(),
  ]);
  return (
    <main className="wrap">
      <header>
        <h1>Armée IA — carte du terrain</h1>
        <p>
          Les zones, les machines et les agents de l&apos;armée, reliés comme des points dans une
          galaxie. Rendu depuis la topologie (source unique).
        </p>
      </header>

      <LiveMap
        topology={topology}
        episodes={episodes}
        hqUrl={process.env.NEXT_PUBLIC_HQ_URL ?? ""}
      />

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

      <section className="runs-section">
        <h2>Runs capturés</h2>
        <p className="muted">
          Chaque run d&apos;une attaque, capturé comme épisode. Choisissez-en un dans la carte
          ci-dessus pour le rejouer, ou ouvrez-le ici pour le détail.
        </p>
        <RunsList episodes={episodes} />
      </section>

      <section className="runs-section">
        <ApprovalDesk
          board={competency?.command ?? null}
          hqUrl={process.env.NEXT_PUBLIC_HQ_URL ?? ""}
        />
      </section>

      <section className="runs-section">
        <FusionPicture fusion={competency?.fusion ?? null} />
      </section>

      <section className="runs-section">
        <Competency snapshot={competency} />
      </section>
    </main>
  );
}
