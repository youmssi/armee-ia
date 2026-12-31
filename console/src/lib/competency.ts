// The competency snapshot the bench writes (bench/console_data.py): the catalogue, the graduated
// playbook, the roster by rank, and a sample assault. The validation boundary where the console
// reads a file the bench wrote — one source of truth, like the terrain topology.

import { z } from "zod";

export const CatalogueMethodSchema = z.object({
  id: z.string(),
  name: z.string(),
  tactic: z.string(),
  layer: z.string(),
  tools: z.array(z.string()),
  requires: z.array(z.string()),
  // Absent in snapshots written before ARM-35.
  trainingGround: z.string().default(""),
});

export const PlaybookEntrySchema = z
  .object({
    method: z.string(),
    name: z.string(),
    layer: z.string(),
    terrain: z.string(),
    seeds: z.number(),
    proficiency: z.number(),
  })
  .passthrough();

export const RosterRankSchema = z.object({
  rank: z.string(),
  masters: z.array(z.string()),
});

export const AssaultStepSchema = z.object({
  method: z.string(),
  name: z.string(),
  rank: z.string(),
  escalated: z.boolean(),
});

export const DefenseMethodSchema = z.object({
  id: z.string(),
  name: z.string(),
  posture: z.string(),
  layer: z.string(),
  measure: z.string(),
  doctrine: z.string(),
});

// Provenance of a posture's worst-case score (ARM-71): the ground that set it, that ground's
// level, and whether the score is a structural gap (never demonstrated) vs a hard-fought defeat.
export const WorstShowingSchema = z.object({
  ground: z.string(),
  level: z.string().nullable(),
  structural: z.boolean(),
});

export const DefenseGradeSchema = z.object({
  tier: z.string(),
  scores: z.record(z.string(), z.number()),
  // Per-posture provenance of the worst-case score (ARM-71). Defaulted for older snapshots.
  worst: z.record(z.string(), WorstShowingSchema).default({}),
  // Continuous robustness — cleanliness x coverage (ADR-026). Defaulted for snapshots
  // captured before ARM-49.
  robustness: z.number().default(0),
  cleanliness: z.number().default(0),
  coverage: z.number().default(0),
});

export const ExplorationProposerSchema = z.object({
  id: z.string(),
  kind: z.string(),
  title: z.string(),
  goal: z.string(),
  // (a) and (b) report a discovered-and-promoted result; (c) reports the mechanism.
  discovered: z.string().optional(),
  tried: z.number().optional(),
  seeds: z.number().optional(),
  mean: z.number().optional(),
  engine: z.string().optional(),
  note: z.string().optional(),
  // null for the live reasoning tier (not pre-computed), boolean for the deterministic proposers.
  promoted: z.boolean().nullable(),
});

export const CampaignSchema = z.object({
  unit: z.string(),
  objective: z.string(),
  objectiveName: z.string(),
  required: z.array(z.string()),
  gapsBefore: z.array(z.string()),
  chain: z.array(z.string()),
  trained: z.array(z.string()),
  gapsAfter: z.array(z.string()),
  covered: z.boolean(),
  source: z.string(),
});

export const AdversaryStepSchema = z.object({
  step: z.string(),
  technique: z.string(),
  name: z.string(),
  // The failure that escalates to the next strategy; null for the last resort (ADR-027).
  escalatesWhen: z.string().nullable(),
});

export const AdversaryTailStepSchema = z.object({
  technique: z.string(),
  name: z.string(),
});

// A proposal on the général's command board (ARM-81): a defensive action at an order level,
// routed by the autonomy gate (ADR-029) to autopilot or to the human.
export const CommandProposalSchema = z.object({
  action: z.string(),
  level: z.string(),
  rationale: z.string(),
  route: z.string(),
  state: z.string(),
  approver: z.string().nullable(),
  scenario: z.string(),
  tier: z.string().nullable(),
});

export const CommandBoardSchema = z.object({
  threshold: z.string(),
  proposals: z.array(CommandProposalSchema),
  autopilot: z.number(),
  awaiting: z.number(),
});

export const FusionExchangeSchema = z.object({
  endpoints: z.array(z.string()),
  hosts: z.array(z.string()),
  quality: z.string(),
  confidence: z.number(),
});

export const FusionSchema = z.object({
  host: z.string(),
  autonomy: z.object({
    autonomy: z.number().nullable(),
    grade: z.number().nullable(),
    offline_cycles: z.number(),
    productive_cycles: z.number(),
  }),
  capacity: z.object({
    capacity: z.number().nullable(),
    carried: z.number(),
    gathered_offline: z.number(),
    budget: z.number(),
    grade: z.number().nullable(),
  }),
  reconstitute: z.object({
    confirmed: z.number(),
    partial: z.number(),
    confirmed_records: z.number(),
    partial_records: z.number(),
    partial_share: z.number().nullable(),
  }),
  correlate: z.object({
    exchanges: z.array(FusionExchangeSchema),
    confirmed: z.number(),
    half: z.number(),
  }),
  fuse: z.object({
    host: z.string(),
    corroborated: z.boolean(),
    corroborating_flows: z.number(),
    lifted: z.number(),
    lifted_records: z.number(),
    confirmed: z.number(),
    partial: z.number(),
  }),
});

export const CompetencySnapshotSchema = z.object({
  catalogue: z.array(CatalogueMethodSchema),
  playbook: z.array(PlaybookEntrySchema),
  roster: z.array(RosterRankSchema),
  assault: z.object({
    objective: z.string(),
    objectiveName: z.string(),
    covered: z.boolean(),
    steps: z.array(AssaultStepSchema),
  }),
  // The defender side may be absent in snapshots written before ARM-31.
  defense: z.array(DefenseMethodSchema).default([]),
  // Per-tier demonstrated proficiency, absent before ARM-32.
  defenseGrades: z.array(DefenseGradeSchema).default([]),
  // How the army discovers and promotes a tactic (the three proposers), absent before ARM-39.
  exploration: z.array(ExplorationProposerSchema).default([]),
  // A unit closing its gap by discovery and training, absent before ARM-41.
  campaign: CampaignSchema.nullable().default(null),
  // The adaptive adversary's chain of strategies (ARM-50/51), absent before ARM-52.
  adversaryChain: z.array(AdversaryStepSchema).default([]),
  // The shared kill-chain tail both strategies converge into (ARM-54), absent before it.
  adversaryTail: z.array(AdversaryTailStepSchema).default([]),
  // The général's command board (ARM-81), absent in snapshots written before it.
  command: CommandBoardSchema.nullable().default(null),
  // hq's fused intelligence picture (ARM-96), absent in snapshots written before it.
  fusion: FusionSchema.nullable().default(null),
});

export type CatalogueMethod = z.infer<typeof CatalogueMethodSchema>;
export type PlaybookEntry = z.infer<typeof PlaybookEntrySchema>;
export type RosterRank = z.infer<typeof RosterRankSchema>;
export type AssaultStep = z.infer<typeof AssaultStepSchema>;
export type DefenseMethod = z.infer<typeof DefenseMethodSchema>;
export type DefenseGrade = z.infer<typeof DefenseGradeSchema>;
export type ExplorationProposer = z.infer<typeof ExplorationProposerSchema>;
export type Campaign = z.infer<typeof CampaignSchema>;
export type AdversaryStep = z.infer<typeof AdversaryStepSchema>;
export type CommandProposal = z.infer<typeof CommandProposalSchema>;
export type CommandBoard = z.infer<typeof CommandBoardSchema>;
export type Fusion = z.infer<typeof FusionSchema>;
export type FusionExchange = z.infer<typeof FusionExchangeSchema>;
export type CompetencySnapshot = z.infer<typeof CompetencySnapshotSchema>;

/** Is a method graduated — proven on a terrain and recorded in the playbook? */
export function isGraduated(snapshot: CompetencySnapshot, methodId: string): boolean {
  return snapshot.playbook.some((entry) => entry.method === methodId);
}

/** The distinct layers across the attacker catalogue and the defensive postures, sorted — the set a
 * layer filter offers. */
export function layersOf(snapshot: CompetencySnapshot): string[] {
  const layers = new Set<string>();
  for (const m of snapshot.catalogue) layers.add(m.layer);
  for (const d of snapshot.defense) layers.add(d.layer);
  return [...layers].sort();
}
