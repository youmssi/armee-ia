import { readdir, readFile } from "node:fs/promises";
import path from "node:path";

import { type Episode, EpisodeSchema } from "@/lib/episode";

// The bench writes captured runs to episodes/ at the repo root, one directory up. Server-only.
const EPISODES_DIR = path.join(process.cwd(), "..", "episodes");

export async function loadEpisodes(): Promise<Episode[]> {
  let names: string[];
  try {
    names = (await readdir(EPISODES_DIR)).filter((n) => n.endsWith(".json"));
  } catch {
    return [];
  }
  const episodes = await Promise.all(
    names.map(async (name) => {
      const raw = await readFile(path.join(EPISODES_DIR, name), "utf-8");
      return EpisodeSchema.parse(JSON.parse(raw));
    }),
  );
  // Group by scenario, then terrain, then defense, so a scenario's runs sit side by side.
  return episodes.sort(
    (a, b) =>
      a.scenario.localeCompare(b.scenario) ||
      a.terrain.localeCompare(b.terrain) ||
      a.defense.localeCompare(b.defense),
  );
}
