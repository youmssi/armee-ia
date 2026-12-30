import Link from "next/link";
import { notFound } from "next/navigation";

import { Replay } from "@/components/Replay";
import { episodeId } from "@/lib/episode";
import { loadEpisodes } from "@/lib/loadEpisodes";
import { loadTopology } from "@/lib/loadTopology";

export async function generateStaticParams() {
  const episodes = await loadEpisodes();
  return episodes.map((ep) => ({ id: episodeId(ep) }));
}

export default async function RunPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const [episodes, topology] = await Promise.all([loadEpisodes(), loadTopology()]);
  const episode = episodes.find((ep) => episodeId(ep) === id);
  if (!episode) notFound();

  return (
    <main className="wrap">
      <header>
        <Link href="/" className="back">
          ← tous les runs
        </Link>
        <h1>
          {episode.scenario} · défense {episode.defense}
        </h1>
        <p>
          Niveau {episode.level} · terrain {episode.terrain === "real" ? "réel" : "synthétique"} —
          rejeu de l&apos;attaque.
        </p>
      </header>
      <Replay episode={episode} topology={topology} />
    </main>
  );
}
