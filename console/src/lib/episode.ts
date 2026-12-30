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
