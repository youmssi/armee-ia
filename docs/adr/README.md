# Architecture decision records

One structural decision = one short, numbered file, never rewritten. When a
decision changes, a new ADR supersedes the old one, whose status becomes
"superseded by ADR-NNN". Template: [`../templates/adr.md`](../templates/adr.md).

| ADR | Decision | Status |
|---|---|---|
| [001](001-monorepo-for-the-army.md) | One repository for the army; clients in their own repository | accepted |
| [002](002-hq-modular-monolith.md) | `hq` is a Go modular monolith; `general` is a separate unit | accepted |
| [003](003-oci-images-docker-and-podman.md) | OCI images for Docker and Podman; the guard is a native service | accepted |
| [004](004-signed-protobuf-contracts.md) | Protobuf contracts and signed messages over NATS | accepted |
| [005](005-postgresql-first.md) | PostgreSQL first; Neo4j and ClickHouse only on measured need | accepted |
| [006](006-documentation-language.md) | Engineering docs in English, doctrine in French | accepted |
| [007](007-documentation-site.md) | Documentation site with Fumadocs, API reference with Scalar | accepted; amended by ADR-035 (a team handbook may live in this repository) |
| [008](008-ai-adversary-brain.md) | The AI adversary reasons through an OpenAI-compatible endpoint | accepted |
| [009](009-real-linux-terrain.md) | A real Linux terrain beside the synthetic lab | accepted |
| [010](010-caldera-adversary-emulation.md) | MITRE Caldera drives the real-terrain adversary | accepted |
| [011](011-guard-enforcement-model.md) | The guard enforces an isolation order by firewalling the machine it protects | accepted |
| [012](012-foothold-eviction.md) | The vanguard evicts a compromised foothold at its own interface | accepted |
| [013](013-treasure-probe-hunt.md) | An unauthenticated connection to the treasure is a hunt signal | accepted |
| [014](014-patrol-beacon-sensor.md) | A call home to a destination off the service map is a beacon | accepted |
| [015](015-decoy-host-tripwire.md) | Any contact with the decoy host is a deception tripwire | accepted |
| [016](016-tarpit-detains-the-scanner.md) | A tarpit on the decoy host detains the scanner to exhaust the enemy | accepted |
| [017](017-legitimate-users-on-the-real-terrain.md) | Legitimate users on the real terrain make the false-alert rate real | accepted |
| [018](018-legitimate-database-client.md) | A legitimate database client, and treasure_intact means the attacker got in | accepted |
| [019](019-console-terrain-map.md) | The console starts as a standalone terrain map rendered from the topology | accepted |
| [020](020-console-app.md) | The console becomes a Next.js app, replay first | accepted |
| [021](021-episode-artifact.md) | A run captured whole — the episode artifact | accepted |
| [022](022-adversary-memory.md) | The adversary remembers — field notes carried between episodes | accepted |
| [023](023-competency-model.md) | The competency model — a catalogue of methods and a proficiency sheet per unit | accepted |
| [024](024-exploration-engine.md) | The exploration engine — one loop, pluggable proposers, measured promotion | accepted |
| [025](025-hq-live-stream.md) | hq streams run events live over SSE | accepted |
| [026](026-robustness-score.md) | A defender's robustness is cleanliness x coverage | accepted |
| [027](027-adversary-strategy-chain.md) | The adversary is a chain of strategies, simplest first | accepted |
| [028](028-next-arcs-lateral-command-capabilities-intel.md) | Four next arcs — lateral movement, human command, a capability registry, and intelligence fusion | proposed |
| [029](029-command-autonomy-gate.md) | The command autonomy gate — human-on-the-loop, deterministic order levels | superseded by ADR-034 (the scalar threshold; the order levels and the approval rule carry over) |
| [030](030-terminal-general.md) | The terminal général — the command loop of Arc B, in a terminal | accepted |
| [031](031-general-orders-reach-the-guards.md) | The général's orders reach the guards through a command file | accepted |
| [032](032-intel-fusion-confidence.md) | A reconstituted fragment is tagged by confidence, rule-based first | accepted |
| [033](033-patrol-flow-correlation.md) | The patrol senses in-lab flows from both ends, and hq correlates them | accepted |
| [034](034-autonomy-gate-decision-function.md) | The autonomy gate decides from an order's effect — blast radius, reversibility, intel confidence; the level is a cap | accepted |
| [035](035-team-handbook-site.md) | A team handbook site in this repository, built with MkDocs Material | accepted |
