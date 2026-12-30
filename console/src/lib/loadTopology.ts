import { readFile } from "node:fs/promises";
import path from "node:path";

import { type Topology, TopologySchema } from "@/lib/terrain";

// The one source of truth is the lab's topology.json, one directory up from the console app.
// Reading and validating it here keeps the console from ever drifting from the terrain the
// bench actually runs. This module is server-only (it touches the filesystem).
const TOPOLOGY_PATH = path.join(process.cwd(), "..", "lab", "shared", "topology.json");

export async function loadTopology(): Promise<Topology> {
  const raw = await readFile(TOPOLOGY_PATH, "utf-8");
  return TopologySchema.parse(JSON.parse(raw));
}
