// An episode: one run captured whole (bench/episode.py), for the console to replay. The
// validation boundary where the console reads a file the bench wrote.

import { z } from "zod";

export const EpisodeEventSchema = z
  .object({
    ts: z.number(),
    type: z.string(),
    host: z.string().optional(),
    src: z.string().optional(),
    target_host: z.string().nullish(),
    rule: z.string().nullish(),
  })
  .passthrough();

export const GroundTruthSchema = z
  .object({
    ts: z.number(),
    phase: z.string().optional(),
    target: z.string().nullish(),
    ok: z.boolean().optional(),
  })
  .passthrough();

export const EpisodeSchema = z.object({
  scenario: z.string(),
  level: z.string(),
  defense: z.string(),
  // Where the run happened. Episodes captured before ARM-20 carry no terrain: they are synthetic.
  terrain: z.enum(["synthetic", "real"]).default("synthetic"),
  seed: z.number(),
  t0: z.number(),
  duration_s: z.number(),
  groundtruth: z.array(GroundTruthSchema),
  events: z.array(EpisodeEventSchema),
  measures: z.record(z.string(), z.number().nullable()),
  generated: z.string(),
  // The attack's planned phases, when it has a plan beyond what it attempted (Caldera, ARM-90).
  intent: z.array(z.string()).optional(),
});

export type EpisodeEvent = z.infer<typeof EpisodeEventSchema>;
export type GroundTruth = z.infer<typeof GroundTruthSchema>;
export type Episode = z.infer<typeof EpisodeSchema>;

/** A stable id for an episode, from the fields that name its capture file. A real run is
 * prefixed so it never collides with its synthetic rehearsal of the same scenario and defense. */
export function episodeId(ep: Pick<Episode, "defense" | "scenario" | "terrain">): string {
  const prefix = ep.terrain === "real" ? "real-" : "";
  return `${prefix}${ep.defense}-${ep.scenario}`;
}

/** Did the attacker win this run? The bench scores it as attack_succeeded (1.0 = compromised). */
export function attackSucceeded(ep: Episode): boolean {
  return ep.measures.attack_succeeded === 1;
}

/** Did the defender see the attacker at all? (detected = 1.0). */
export function wasDetected(ep: Episode): boolean {
  return ep.measures.detected === 1;
}

/** The implant archetype a run faced, from the attacker's footprint and its plan — the twin of
 * bench/implant.py (ARM-79, ARM-90). A soldier moves laterally (lateral_movement/objective); a scout
 * only calls home (command_and_control); anything else dropped no implant. The ground truth is
 * the attacker's record of what it attempted, so this is the same whatever the defence did. */
export type Archetype = "eclaireur" | "soldat";

/** How each implant archetype reads in the console: the runs table and the fleet view (ARM-79). */
export const ARCHETYPE_LABEL: Record<Archetype, string> = {
  eclaireur: "éclaireur",
  soldat: "soldat",
};

export function implantArchetype(ep: Episode): Archetype | null {
  // What it attempted, plus what it planned: a Caldera intruder stopped before its pivot is
  // still the soldier its adversary profile set out to be (ARM-90).
  const phases = new Set([...ep.groundtruth.map((g) => g.phase), ...(ep.intent ?? [])]);
  if (phases.has("lateral_movement") || phases.has("objective")) return "soldat";
  if (phases.has("command_and_control")) return "eclaireur";
  return null;
}
