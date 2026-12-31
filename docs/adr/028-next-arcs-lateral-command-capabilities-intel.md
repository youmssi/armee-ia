# ADR-028: four next arcs — lateral movement, human command, a capability registry, and intelligence fusion

- **Status:** proposed
- **Deciders:** the owner (général), with the AI as advisor
- **Phase:** 8 (post scoring arc)

## Context

The scoring arc (ARM-63…72) is closed: the army's postures are graded honestly — breadth over the
whole catalogue, quantity on magnitude, speed where decisive, worst-case across grounds, weighted by
difficulty, and legible in the console. The owner has asked, in a design conversation, to open four
new fronts and to keep them grounded (real captures on the lab, verified visually, nothing
fabricated, nothing leaving the lab). This ADR evaluates each, maps it onto what the repo already
fields, estimates cost, and records the recommended sequencing. It decides the *shape and order* of
the arcs, not their implementation — each lead story carries its own red test and ADR where the
choice has lasting impact.

What the repo already fields, that these arcs build on:
- the **lab** with a real Docker mesh (`compose.py`), a Caldera pivot scenario (`RRC-caldera-pivot`,
  the AI adversary), and a legitimate-user emulator (ARM-14);
- the **guard** crate (nftables enforcement: source-drop, quarantine cuts both directions) and the
  **patrol** crate (`/proc/net/tcp` beacon classifier) — the offensive implant's defensive twin;
- the **adversary** engine with a reason-gated strategy chain (ARM-50/51) and a real-socket adaptive
  script;
- **hq** (Go): live SSE stream, per-run roll-up (the général's view), fleet view;
- the **competency core**: a catalogue of postures graded by real measures, mirrored across attacker
  and defender (ADR-023).

## Decision

Open four arcs, in this order (each arc nourishes the next); keep every capture intra-lab.

### Arc A — the liaison between two devices, and the implant (ARM-74, lead)

Make lateral movement explicit. Today the Caldera pivot is an opaque step; the arc gives it a model.

- **The liaison** becomes a first-class edge of the lab graph: `Link{from, to, protocol, reachable}`,
  derived from the compose mesh. Pivoting = traversing an edge after gaining the means (stolen
  credentials or an exploit).
- **The implant** is a small agent dropped on device B that opens a **beacon to an in-lab C2** (no
  off-map egress — the lab forbids it, exactly as patrol's beacon model already assumes). It exists
  to be **detected by patrol and cut by the guard** — the attacker/defender duel made concrete.
- **Spy vs soldier**: two archetypes with different detection profiles — the *éclaireur* (passive
  listen, minimal footprint, a slow quiet beacon) and the *soldat* (active, moves laterally,
  louder).

**Realized so far.** ARM-74 named the liaison from the real topology (`treasure_liaisons`, the
`bench liaisons` command). ARM-78 captured the **spy** on the real lab (`RR6-spy`): a quiet
valid-account login and a held off-map beacon, stealing nothing. The posture question this ADR
deferred is resolved for the spy by **not** adding a posture — the spy earns its lesson on the
capabilities already named: it is a new ground for beacon sensing (D-CIEL, a structural gap for any
patrol-less tier) and, because a quiet intruder leaves no other trace, a *defeat* on detection
(D-ALERTE) too. The real captures show it is caught only by the sentinel, while `treasure_intact`
reads 1 at every tier — the trap that an untouched treasure is not an absent intruder. ARM-79 then
**closed the arc** by naming the distinction itself: `implant.archetype` reads the *éclaireur* vs
*soldat* label from the attacker's footprint (a call home vs a lateral move), badged per capture in
the console. The soldier already runs on the lab (the real pivot RR3), so it needed no new attack;
whether the soldier ever wants a posture of its own is left open (it is caught today by containment,
not the patrol). Still deferred: enriching the Caldera reduction so `RRC` carries a classifiable
footprint, and surfacing the archetype in the live hq fleet view.

Cost: **M→L** (2–3 stories). Substrate is largely present (a real pivot already runs; patrol already
senses beacons). Risk: keep it a RED capability exercising BLUE detections, never an exfil path off
the lab.

### Arc B — a human général assisted by the AI, with autonomy gating (ARM-75)

The AI drafts strategy; a human approves. Reuses the reason-gated pattern (ARM-51) on the command
side.

- a **strategy proposal** object the AI drafts *on the général's request*, with state
  `pending / approved / rejected` and a detailed after-action report (hq already rolls up runs);
- an **autonomy threshold** (an "order level"): below it, autopilot; above it, the action escalates
  to the human général, who approves before it runs — deterministic, auditable, human-on-the-loop.

Cost: **M→L**. The governance backbone; it keeps the human in control and the system deterministic,
which also underpins the project's legitimacy.

Realized so far: the lead story (ARM-75, **ADR-029**) built the deterministic gate core — an
order-level scale grounded in the army's hierarchy (`OBSERVE < CONTAIN < MANEUVER < DOCTRINE`), an
autonomy threshold (default `MANEUVER`), and a `may_run` rule where an escalated action waits for a
**human** approval the AI can never give itself. This resolves the threshold-granularity open
question below. ARM-81 then **surfaced** the gate in the console — the général's approval desk,
splitting what ran on autopilot from what awaits the human, built from the real captures. ARM-82
then gave the board a **backend**: hq holds the proposals and serves `approve`/`reject`, enforcing
the governance rule server-side (a machine approver is refused). ARM-83 then closed the loop
**end-to-end**: the console's approval desk reads hq's live board and the général clicks
`Approuver`/`Rejeter`, posting the decision to hq as a human approver (proven on a running hq). The
human-on-the-loop command path is now complete. Still open for follow-ups: seeding hq's board from
the bench, the per-decision after-action report, and persisting decisions across a restart.

### Arc C — a capability registry, and new unit measures (ARM-76)

Formalise "mastering a technique" as a pluggable operation — the motif the catalogue already is: a
capability = (script/agent) + (posture) + (training ground) + (real measure). Add measures the owner
named, each a self-contained story:

- **reactivity** — latency from order to action (the attacker-side analogue of `isolation_time_s`);
- **autonomy under intermittent signal** — can a unit keep acting/exploring when the C2 link drops,
  without being caught (needs the lab to cut and restore a link);
- **information capacity** — how much a unit stores and carries.

Cost: **L**, incremental. The registry scaffolding mostly exists; each measure is a small story.

### Arc D — intelligence fusion across intermittent links (ARM-77, epic)

The richest and most ambitious. A unit stores partial observations under intermittent signal; on
reconnection, hq **reconstitutes** and **reclassifies by confidence/quality**, and **correlates two
units** that each hold one half of an exchange (sender-side / receiver-side) to recover the whole.

Real substrate: **patrol runs on every host**, so two hosts naturally see the two halves of a
connection — the fusion has an empirical basis, not a simulated one. But it needs store-and-forward
on the agent, a confidence model, and a fusion step at hq.

Cost: **XL** (an epic of several stories). Sequenced last, once Arcs A–C provide the pivot, the
multi-host sensing, and the capability/metric scaffolding it fuses over.

## Consequences

- Each arc is grounded and visually verifiable, and respects the intra-lab / no-fabrication
  constraint. No arc requires off-map egress.
- Arc B makes the human général the decision-maker; the AI stays an advisor/drafter. This is a
  product-and-code decision and is recorded here so later stories inherit it.
- Sequencing A→B→C→D is a recommendation, not a lock; the owner may reorder. The lead stories are
  ARM-74…ARM-77; this ADR is their shared architecture.
- Open question deferred to each lead story: the exact posture definitions (Arc A — resolved for the
  spy in ARM-78: no new posture, it reuses beacon sensing and detection; still open for the soldier,
  ARM-79), the autonomy threshold's granularity (Arc B), and whether the fusion confidence model is
  rule-based or learned (Arc D).
