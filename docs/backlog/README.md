# Backlog

One file per story, `ARM-<n>-<slug>.md`, from [`../templates/story.md`](../templates/story.md).
Stories are taken in the order of this table, which is not always numeric; a story
starts only when its dependencies are merged.

| Story | Title | Phase | Status |
|---|---|---|---|
| [ARM-1](ARM-1-playbook-foundation.md) | Repository foundation: workflow, architecture, ADRs | 0 | done |
| [ARM-2](ARM-2-lab-bench-doctrine.md) | Isolated lab, test bench and the first measured principles | 0 | done |
| [ARM-3](ARM-3-veteran-attacker.md) | Veteran attacker: evasive techniques that rules alone miss | 0 | done |
| [ARM-4](ARM-4-ai-adversary.md) | AI-adversary level: an attacker that reasons and adapts | 0 | done |
| [ARM-5](ARM-5-report-contract.md) | First contract: the standard report and its signed envelope | 1 | done |
| [ARM-6](ARM-6-decoys.md) | Decoys: fake accounts, files and services | 1 | done |
| [ARM-8](ARM-8-real-terrain.md) | Real Linux terrain and its host telemetry | 1 | done |
| [ARM-8b](ARM-8b-caldera-adversary.md) | MITRE Caldera: a release-only adversary level on the real terrain | 1 | done |
| [ARM-7](ARM-7-guard-prototype.md) | Guard prototype (Rust): enforce the isolation order on the real terrain | 1 | done |
| [ARM-9](ARM-9-vanguard.md) | Vanguard: assumed-breach eviction of a compromised foothold | 1 | done |
| [ARM-10](ARM-10-early-hunt.md) | Early hunt: catch the foothold's recon before it pivots | 1 | done |
| [ARM-11](ARM-11-patrol.md) | Patrol: catch the foothold's call home before it even scans | 1 | done |
| [ARM-12](ARM-12-real-decoy.md) | Deception on the real terrain: the decoy host as a tripwire | 1 | done |
| [ARM-13](ARM-13-tarpit.md) | Exhaust the enemy: a tarpit that detains the scanner | 1 | done |
| [ARM-14](ARM-14-legitimate-users.md) | Legitimate users on the real terrain: a real false-alert rate | 1 | done |
| [ARM-15](ARM-15-benign-db-client.md) | A legitimate database client, and treasure_intact means the attacker got in | 1 | done |
| [ARM-16](ARM-16-console-map.md) | The console, part 1: a live map of the terrain | 6 | done |
| [ARM-17](ARM-17-console-app.md) | The console app (Next.js): the terrain map as a live React view | 6 | done |
| [ARM-18](ARM-18-console-episode.md) | Capture a run as an episode, and list the runs in the console | 6 | done |
| [ARM-19](ARM-19-console-replay.md) | Replay a run on the map: the attack and the defence unfolding | 6 | done |
| [ARM-20](ARM-20-real-episodes.md) | Capture a real-terrain run as an episode: the console replays a real attack | 6 | done |
| [ARM-21](ARM-21-adversary-memory.md) | The adversary remembers: field notes carried between episodes | 7 | done |
| [ARM-22](ARM-22-competency-core.md) | The competency core: a catalogue of methods and a proficiency sheet per unit | 7 | done |
| [ARM-23](ARM-23-exploration-proposer-a.md) | Exploration proposer (a): parameter search, promoted by the gate | 7 | done |
| [ARM-24](ARM-24-exploration-proposer-b.md) | Exploration proposer (b): plan search through the catalogue's prerequisites | 7 | done |
| [ARM-25](ARM-25-real-promotion.md) | Promotion: graduate a tactic validated on the real terrain into the playbook | 7 | done |
| [ARM-26](ARM-26-train-from-playbook.md) | Train from the playbook: a unit's competency grows toward the mastered level | 7 | done |
| [ARM-27](ARM-27-escalation.md) | Escalation soldier → elite: the hierarchy covers an assault | 7 | done |
| [ARM-28](ARM-28-close-the-loop.md) | Close the loop: a unit discovers and trains the competencies it lacks | 7 | done |
| [ARM-29](ARM-29-console-competency.md) | Surface the competency system in the console | 7 | done |
| [ARM-30](ARM-30-defender-competency.md) | The defender's side of the competency core | 7 | done |
| [ARM-31](ARM-31-console-defender.md) | Surface the defender catalogue in the console | 7 | done |
| [ARM-32](ARM-32-defender-grades.md) | Grade each defender tier on its eligible measures | 7 | done |
| [ARM-33](ARM-33-containment-grade.md) | Grade containment from a real Caldera run | 7 | done |
| [ARM-34](ARM-34-proposer-llm.md) | Proposer (c): the elite's LLM reasoning | 7 | done |
| [ARM-35](ARM-35-console-interactive.md) | Interactive console panels (filter, open a ground) | 7 | done |
| [ARM-36](ARM-36-live-map-replay.md) | Replay an episode on the live map | 7 | done |
| [ARM-37](ARM-37-elite-plans.md) | The elite plans the chain (proposer c over the catalogue) | 7 | done |
| [ARM-38](ARM-38-replay-speed.md) | Speed controls on the replay timeline | 7 | done |
| [ARM-39](ARM-39-console-exploration.md) | Surface the exploration engine in the console | 7 | done |
| [ARM-40](ARM-40-elite-campaign.md) | The elite drives the gap-closing campaign | 7 | done |
| [ARM-41](ARM-41-console-campaign.md) | Surface the self-improvement campaign in the console | 7 | done |
| [ARM-42](ARM-42-attack-beam.md) | Animate the attacker's path on the replay | 7 | done |
| [ARM-43](ARM-43-hq-live-stream.md) | hq live surface: the SSE run-event stream | 7 | done |
| [ARM-44](ARM-44-bench-emit.md) | the bench feeds hq: stream a captured episode as a live run | 7 | done |
| [ARM-45](ARM-45-console-live.md) | the console follows a run live off hq | 7 | done |
| [ARM-46](ARM-46-live-run-picker.md) | a live run picker fed by hq | 7 | done |
| [ARM-47](ARM-47-hq-persistence.md) | hq persists runs so history survives a restart | 7 | done |
| [ARM-48](ARM-48-hq-retention.md) | hq retention: cap how many run files are kept | 7 | done |
| [ARM-49](ARM-49-robustness-score.md) | a continuous robustness score per defender | 7 | done |
| [ARM-50](ARM-50-adversary-strategy-chain.md) | the adversary chains strategies, escalating on failure | 7 | done |
| [ARM-51](ARM-51-reason-gated-escalation.md) | the chain escalates on the specific failure, not just any | 7 | done |
| [ARM-52](ARM-52-console-adversary-chain.md) | surface the adaptive adversary's chain in the console | 7 | done |
| [ARM-53](ARM-53-unreachable-vs-wrong-password.md) | the adversary tells an unreachable host from a wrong password | 7 | done |
| [ARM-54](ARM-54-console-killchain-tail.md) | the console shows the shared kill-chain tail | 7 | done |
| [ARM-55](ARM-55-hq-run-summary.md) | the général's roll-up: a per-run summary in hq | 7 | done |
| [ARM-56](ARM-56-console-command-view.md) | the général's command view in the console | 7 | done |
| [ARM-57](ARM-57-fleet-view.md) | the général over the whole battlefield (fleet view) | 7 | done |
| [ARM-58](ARM-58-adaptive-live-capture.md) | the adaptive adversary, captured live on the containerized lab | 7 | done |
| [ARM-59](ARM-59-hq-outcome.md) | the outcome reaches hq: the général sees how a run ended | 7 | done |
| [ARM-60](ARM-60-console-verdict.md) | the général reads the verdict: a run's outcome in the command view | 7 | done |
| [ARM-61](ARM-61-ci-gates.md) | green the CI gates: ruff format and the Refs trailer | 7 | done |
| [ARM-62](ARM-62-fleet-outcome.md) | the battlefield verdict: fleet-wide outcomes in the général's view | 7 | done |
| [ARM-63](ARM-63-breadth-aware-coverage.md) | breadth-aware robustness coverage: progresser sans plafonner | 7 | done |
| [ARM-64](ARM-64-vanguard-full-breadth.md) | vanguard earns full breadth: decoy + tarpit captured on the real lab | 7 | done |
| [ARM-65](ARM-65-graded-stolen-time.md) | distinguer des gains serrés: stolen time graded on its magnitude | 7 | done |
| [ARM-66](ARM-66-beacon-sensing-posture.md) | the sentinel earns a seventh posture: beacon sensing, captured on the real Caldera lab | 7 | done |
| [ARM-67](ARM-67-graded-isolation-speed.md) | distinguer les gains serrés sur le temps: isolation speed graded on the decisive pivot | 7 | done |
| [ARM-68](ARM-68-worst-case-aggregation.md) | a tier must hold on every ground: worst-case aggregation replaces best-run | 7 | done |
| [ARM-69](ARM-69-gate-lockout-posture.md) | locking the gate: a ninth posture for the enforced brute-force lockout | 7 | done |
| [ARM-70](ARM-70-difficulty-weighted-worst-case.md) | a defeat on a harder adversary costs less: difficulty-weighted worst-case | 7 | done |
| [ARM-71](ARM-71-worst-case-legible-in-console.md) | the console explains each worst-case score: structural gap vs forgiven defeat | 7 | done |
| [ARM-72](ARM-72-scoring-arc-consolidation.md) | consolidation of the scoring arc: clear debt, harden invariants, confirm coherence | 7 | done |
| [ARM-73](#) | roadmap: four next arcs (ADR-028) — lateral movement, human command, capability registry, intelligence fusion | 8 | done |
| [ARM-74](ARM-74-liaison-and-implant.md) | the liaison between two devices: the bridge the pivot rides, from the real topology (Arc A step 1) | 8 | done |
| [ARM-78](ARM-78-passive-spy.md) | the passive spy: an implant that lands quietly and only beacons, caught on the real lab by the patrol alone (Arc A step 2) | 8 | done |
| [ARM-79](ARM-79-implant-archetype.md) | spy or soldier: name the implant archetype from its footprint and badge it in the console (Arc A step 3, closes the arc) | 8 | done |
| [ARM-80](ARM-80-handoff-overview.md) | handoff overview: a single entry point to resume the project with full context (cap, roadmap, decisions, playbook, resources) | 8 | done |
| [ARM-75](ARM-75-human-general-ai-advisor.md) | a human général assisted by the AI: the deterministic autonomy gate (order levels, human approval) — Arc B lead (ADR-029) | 8 | done |
| [ARM-81](ARM-81-approval-desk.md) | the général's approval desk: the autonomy gate made visible in the console — autopilot vs awaiting the général (Arc B) | 8 | done |
| [ARM-82](ARM-82-hq-command-board.md) | hq holds the général's board: the approve/reject backend, with the governance rule enforced server-side (Arc B) | 8 | done |
| [ARM-83](ARM-83-approval-desk-buttons.md) | the général's real buttons: approve/reject in the console wired to hq, end-to-end (Arc B) | 8 | done |
| [ARM-84](ARM-84-terminal-general.md) | the terminal général: state an objective, the AI drafts the orders, approve the escalated ones at the prompt (Arc B) | 8 | done |
| [ARM-85](ARM-85-orders-reach-the-guards.md) | the général's orders reach the guards: an approved isolation changes the packet filter (Arc B) | 8 | done |
| [ARM-86](ARM-86-capability-registry.md) | the capability registry: every technique as hand + posture + ground + measure, checked (Arc C step 1) | 8 | done |
| [ARM-87](ARM-87-order-reactivity.md) | reactivity: how fast an order of the général is in force on the guards (Arc C measure 1) | 8 | done |
| [ARM-88](ARM-88-release-order.md) | the général lifts an isolation it gave: release orders, approved and measured like any order (Arc B) | 8 | done |
| [ARM-89](ARM-89-archetype-in-fleet.md) | the intruder's archetype in hq's fleet view: soldier or scout counted on the battlefield (Arc A follow-up) | 8 | done |
| [ARM-90](ARM-90-caldera-archetype.md) | a Caldera intruder is classed by its attack plan: stopped before its pivot, still a soldier (Arc A follow-up) | 8 | done |
| [ARM-91](ARM-91-implant-autonomy.md) | the autonomous implant under intermittent command: the général cuts it off, it keeps operating (Arc C) | 8 | done |
| [ARM-92](ARM-92-information-capacity.md) | information capacity: how much the implant stores while cut off and carries out when the link returns (Arc C) | 8 | done |
| [ARM-93](ARM-93-confidence-tagging.md) | intelligence fusion step one: a fragment carried in from a blackout is held as partial, not fact (Arc D) | 8 | done |
| [ARM-94](ARM-94-flow-correlation.md) | the patrol hears both ends of an in-lab flow, hq joins the two halves into one confirmed exchange (Arc D) | 8 | done |
| [ARM-95](ARM-95-fuse-confidence.md) | the fusion payoff: a flow seen from both ends raises the fragments an implant carried in from a blackout (Arc D) | 8 | done |
| [ARM-96](ARM-96-console-fusion.md) | hq's fused picture on the console: firm against partial, and what a flow raised (Arc D) | 8 | done |
| [ARM-97](ARM-97-tethered-contrast.md) | the tethered implant captured as a contrast: cut off, it goes dormant (autonomy 0, capacity 0) | 8 | done |
| [ARM-98](ARM-98-console-measures.md) | the implant's autonomy and capacity shown on the console beside the fused picture | 8 | done |
| [ARM-76](ARM-76-capability-registry-and-unit-measures.md) | a capability registry, and new unit measures (reactivity, autonomy, information capacity) | 8 | planned |
| [ARM-77](ARM-77-intelligence-fusion.md) | intelligence fusion across intermittent links: reconstitute and correlate the two halves of an exchange | 8 | planned |
| [ARM-99](ARM-99-autonomy-decision-function.md) | the autonomy gate decides from an order's effect: blast radius, reversibility, intel confidence; the level is a cap (ADR-034) | 8 | planned |
| [ARM-100](ARM-100-measure-distributions.md) | a validation suite: every unit measure played over many episodes, reported as a distribution with its spread | 8 | planned |
| [ARM-101](ARM-101-attacker-diversity.md) | a varied, parametric attacker, so the archetype is read from what the defence saw, not from the attacker's own label | 8 | planned |
| [ARM-102](ARM-102-realistic-link-loss.md) | realistic link loss: a partial, intermittent, one-way link, not only a clean cut and release | 8 | planned |
| [ARM-103](ARM-103-guard-target-state.md) | the guards converge on a reconciled target state, and a guard that comes back resynchronises | 8 | planned |
| [ARM-104](ARM-104-fusion-source-weighting.md) | fusion weighs its sources: independent corroboration, contradictions kept, one planted feed cannot firm the picture | 8 | planned |
| [ARM-105](ARM-105-negative-and-false-positive-tests.md) | negative tests: an innocent host isolated, a false picture firmed, a harmful order offered, and what each mistake costs | 8 | planned |
| [ARM-106](ARM-106-team-handbook-site.md) | a handbook a team can follow: install, configure, test, and the CLI and API reference, in a site built from docs/ | 8 | done |
| [ARM-108](ARM-108-rename-to-shu.md) | the product is named shù, its command `shu`; repository, module path and wire contract kept for now | 8 | done |
| [ARM-107](ARM-107-shu-command.md) | `shu`: one command that opens the terminal général | 8 | done |
| [ARM-109](ARM-109-launch-banner.md) | the général opens with the emblem and a Bamiléké proverb read at its source | 8 | done |
| [ARM-110](ARM-110-shu-contract-and-publisher.md) | a shu.v1 contract beside the frozen armee.v1, and the publisher MRVIN100 and the site named in the repository | 8 | done |
| [ARM-111](ARM-111-proverb-attribution.md) | proverbs name where they come from (a people, Africa, an author) instead of a link, and the list widens to Cameroon and Africa | 8 | done |
| [ARM-112](ARM-112-repository-renamed.md) | the repository is youmssi/shu: Go module path, links, clone commands and story headers follow | 8 | done |
| [ARM-113](ARM-113-site-domain.md) | the product site is shu.mrvin100.de, without the accent | 8 | done |
| [ARM-114](ARM-114-drop-armee-contract.md) | the frozen armee.v1 contract is removed and shu.v1's go_package follows the module path (one accepted contract break) | 8 | done |
| [ARM-115](ARM-115-readme-logo.md) | the README and the handbook show the shù logo, the spider in the lozenge | 8 | done |
