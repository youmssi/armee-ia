import { readFile } from "node:fs/promises";
import path from "node:path";

import { type CompetencySnapshot, CompetencySnapshotSchema } from "@/lib/competency";

// The bench writes the competency snapshot next to its doctrine, one directory up. Server-only.
// `python -m bench console-data` refreshes it; a Python test guards it against drift.
const SNAPSHOT_PATH = path.join(process.cwd(), "..", "bench", "competency.snapshot.json");

export async function loadCompetency(): Promise<CompetencySnapshot | null> {
  try {
    const raw = await readFile(SNAPSHOT_PATH, "utf-8");
    return CompetencySnapshotSchema.parse(JSON.parse(raw));
  } catch {
    return null;
  }
}
