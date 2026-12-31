### ARM-99 — the autonomy gate decides from an order's effect: blast radius, reversibility, intel confidence (Arc B follow-up)

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-75 (the gate), ARM-84 (terminal général), ARM-85 (orders reach the guards),
ARM-88 (release orders), ARM-95 (fused picture), ADR-029, ADR-031, **ADR-034** — all merged except
ADR-034, which this story implements  ·
**Size:** M  ·  **Theme:** what runs without a human follows the real risk of an order

#### Why

The gate routes an order by its level alone (ADR-029). So `contain-foothold:db` isolates the
treasure and `contain-foothold:users` cuts every legitimate user, both on autopilot, because both
are `CONTAIN`. An order built on a partial fragment runs like one built on a confirmed flow. And
the threshold is a command-line flag nobody records changing. The général cannot trust an
autopilot that leaves no audit trail. ADR-034 replaces the scalar threshold with a decision
function; this story builds it, test first, on top of the existing gate.

#### Decision

ADR-034. In short: autopilot only if the level is below the cap **and** `blast_radius` is `low`
**and** the order is `reversible` **and** `intel_confidence` is `firm`; an irreversible order
always escalates; the level can only lower autonomy; every proposed order is recorded with its
three factors before it runs (fail closed); loosening the policy is a gated `DOCTRINE` proposal;
the console shows the three factors.

Choices made here, conventional and reversible:

- Band bounds start at: `low` = one host, not the treasure and not the users' host; `high` = the
  treasure, the users' host, or more than 3 hosts; `medium` otherwise. They live in
  `bench/command_policy.yaml`, the one file that owns them.
- A strategy item cites its basis as `order:target@obs1,obs2` (observation ids from hq's fused
  picture). The existing `order` and `order:target` forms stay valid and mean "no basis cited",
  so they resolve to `partial` and escalate.

#### Behaviour

| Where | Before | After |
|---|---|---|
| `bench general`, `contain-foothold:ws2` on a confirmed beacon | autopilot | autopilot (one workstation, reversible, firm) |
| `bench general`, `contain-foothold:db` | autopilot (`CONTAIN`) | escalates: `blast_radius high` (the treasure) |
| `bench general`, `contain-foothold:users` | autopilot | escalates: `blast_radius high` (users' host, three zones) |
| `bench general`, `contain-foothold:ws2` on a fragment carried in from a blackout | autopilot | escalates: `intel_confidence partial` |
| `bench general`, `inscribe-doctrine` with the cap lifted to `DOCTRINE+` | could run alone | escalates: irreversible |
| `bench general --threshold DOCTRINE` | widens autopilot, unrecorded | refused at run time; loosening is a gated proposal on hq's board |
| hq board, every proposal | level, route | level, route, `blast_radius`, `reversibility`, `intel_confidence`, decider |
| console approval desk | level badge only | level badge plus the three factors, in French |
| hq unreachable, autopilot order | runs, "non consigné" | does not run, "non exécuté" |

#### Acceptance criteria (each written as a failing test first)

- [ ] **Truth table.** The decision function returns `auto` for exactly one combination,
  `low` + `reversible` + `firm` below the cap, and `escalate` for the 11 others
  (`tests/test_command_decision.py`, parametrised over all 12).
- [ ] **Irreversible always escalates**, even with `low` radius, `firm` intel and the cap lifted
  above `DOCTRINE`.
- [ ] **The level is a cap.** A `MANEUVER` order with `low` + `reversible` + `firm` escalates; a
  `CONTAIN` order with `high` radius escalates. No input makes the function return `auto` for a
  level at or above the cap.
- [ ] **Blast radius from the topology.** On the committed `lab/shared/topology.json`:
  `contain-foothold:ws2` and `contain-foothold:web` are `low` (one host, neither the treasure nor
  the users' host, even across two zones); `contain-foothold:db` is `high`; `contain-foothold:users` is `high`;
  every `isolate-zone` is `high` (the users' host stands in all three zones, and `vault` also holds
  the treasure); a report is `low`. The hosts are read through `isolation_for`, never listed by
  hand.
- [ ] **Reversibility from the catalogue.** Every order in `orders.yaml` gets a declared
  `reversible` or `irreversible`; an order id with no declaration is irreversible; a test fails if
  a catalogue order with an isolating effect has no release counterpart yet is marked reversible.
- [ ] **Confidence from the fused picture.** An item citing only confirmed observations is `firm`;
  citing one partial fragment, one half flow, or nothing is `partial`; citing an unknown id is
  dropped and reported, as an unknown target is today.
- [ ] **One record per proposed order**, autopilot included, carrying the three factors, the level,
  the decision and the decider, written before the order is carried out.
- [ ] **Fail closed.** If the record cannot be written, an autopilot order is not carried out and
  is reported "non exécuté"; the command file is untouched.
- [ ] **Policy changes are gated.** At run time a setting that tightens the policy is applied and
  recorded; one that loosens it is refused with a message naming the gated path. A loosening
  proposal runs only after a human approves it; the machine ids are refused as approvers (ADR-029).
- [ ] **ADR-029 tests stay green** without edits to their assertions: the gate's existing
  behaviour for the default cap with `low` + `reversible` + `firm` orders is unchanged.
- [ ] **hq** stores and returns the three factors on each proposal (additive JSON fields; an
  older client that ignores them still works); `go test ./...` covers the new fields.
- [ ] **Console** renders the three factors on each card; `ApprovalDesk.test.tsx` checks a card
  with `high` radius shows it, and a snapshot fixture without the fields still renders.
- [ ] **End to end on the real terrain**: `bench general` with the scripted planner, objective
  "contain the treasure host", shows the order escalating with `blast_radius high`, and the
  command file is unchanged until a human approves.
- [ ] `ruff format --check`, `ruff check`, `pytest`, `go test`, `npm run test` and `npm run build`
  clean.

#### Tasks (in order, each red then green)

1. Write `tests/test_command_decision.py`: the 12-row truth table, irreversible-always, level-cap.
   Then add the pure `decide(level, blast_radius, reversibility, intel_confidence, policy)` to
   `bench/command.py`, beside `route`.
2. Test blast radius on the committed topology (the cases above). Then add the pure
   `blast_radius(order, target, topology, policy)` built on `isolation_for`, and
   `bench/command_policy.yaml` with the bounds and the level cap.
3. Test reversibility over the whole catalogue. Then add a `reversible:` key to each order in
   `bench/orders.yaml` and read it in `load_orders`.
4. Test confidence on a small fused picture built from the ARM-95 fixtures. Then extend `resolve`
   to parse `@obs` and add the pure `intel_confidence(basis, picture)` over `bench/fusion.py`.
5. Test the record and fail-closed paths with a board stand-in that raises. Then change `run_turn`
   to route through `decide`, record before carrying out, and stop on a failed record.
6. Test the policy path: tighten applies, loosen is refused, a loosening proposal needs a human.
   Then replace the free `--threshold` flag with a tighten-only override and the gated proposal.
7. hq: add the factor fields to `CommandProposal` and the policy to `CommandBoard`; tests first in
   `hq/command_test.go`.
8. Console: show the factors on `ApprovalDesk`, labels in French (`rayon d'impact`,
   `réversible`, `renseignement ferme/partiel`); vitest first.
9. Record this delivery in `docs/backlog/README.md`, mark ADR-034 realised, and attach the real
   end-to-end transcript to the PR.

#### Out of scope

- Applying the function to the guard's and the defender's own reflexes; they stay local and
  autonomous (ADR-011, ADR-012). Their false isolations are measured in ARM-105.
- Learning the band bounds or a continuous score (ADR-032's later question).
- Weighting sources inside the fused picture: ARM-104 defines `disputed`; until it lands,
  `intel_confidence` reads the two levels ARM-95 produces.
- Moving the record and the policy into the signed hq channel (ADR-004).
