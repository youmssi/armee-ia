### ARM-102 — realistic link loss: a partial, intermittent, one-way link, not only a clean cut and a clean release

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-91 (autonomy), ARM-92 (information capacity), ARM-97 (tethered contrast),
ARM-100 (validation suite) — merged except ARM-100  ·
**Size:** L  ·  **Theme:** autonomy measured under the links a field unit really has

#### Why

The autonomy and capacity measures (ARM-91, ARM-92) cut the implant off with the général's own
quarantine and later its release (ARM-87, ARM-88): the guard drops every packet, then lets every
packet through. The link is either perfect or gone, once. A unit in a weak-signal zone rarely sees
that. It sees a link that loses some packets, lags, carries little, comes and goes, or works one
way only. An implant that scores 1.0 across one clean blackout may stall on a link that flaps every
few seconds, or carry its store out twice, or half. The measure cannot tell, because the lab never
offers that link.

#### Decision

- **A neutral lab substrate degrades the link; the général's quarantine stays the clean cut.**
  The bench applies a link profile to the foothold's lab interfaces with the kernel's network
  emulation (`tc netem` in the container's own network namespace). It is a lab control, not an
  order: the defence does not see it and the général does not give it. The clean quarantine cut
  of ARM-91 stays as one profile among the others, so today's captures still mean what they mean.
- **Link profiles are data**, declared per scenario and seeded:

  | Profile | What the link does |
  |---|---|
  | `clean-cut` | today's behaviour: the général quarantines, then releases |
  | `lossy` | the link stays up but drops a share of packets and adds latency with jitter |
  | `thin` | the link stays up with a low bandwidth cap |
  | `flapping` | the link goes down and up on a seeded schedule of short windows |
  | `one-way` | outbound works, inbound is dropped (the implant can send, never hear back) |

- **The implant journals the link quality it met, per cycle**: `reached`, `degraded` (reached,
  but over the latency bound or with failed attempts first) or `down`. The probe stays the one
  ARM-91 uses (reaching a live in-lab host); only its verdict gains a middle value.
- **The measures read the three states.** Autonomy stays "productive cycles / down cycles", so
  ARM-91's value is unchanged on a clean cut. Two companions join it: **degraded-mode work**
  (productive cycles / degraded cycles) and **carry integrity** (records carried out exactly once
  / records staged), which exposes a carry lost or duplicated on a flapping or one-way link.
- **Safety of the substrate**: a profile touches only interfaces on the lab networks declared in
  `lab/shared/topology.json`, only inside lab containers, and is cleared at the end of every
  episode, failure included. The bench reads the queueing rules back before and after.

#### Behaviour

| Where | Before | After |
|---|---|---|
| `bench/scenarios-real.yaml` | `RR7-autonomy` (clean cut) | unchanged, plus `RR7-link` with `link: lossy | thin | flapping | one-way` and a seed |
| implant journal | heartbeat `offline: true/false` | heartbeat `link: reached | degraded | down` (`offline` kept for old captures) |
| `bench autonomy` | `autonomie 1.0` | `autonomie 1.0 · travail dégradé 0.8 · intégrité du transport 1.0` (illustrative) |
| old captures (`captures/real-vanguard-RR7*.jsonl`) | read as today | still read as today: `offline: true` is `down`, `false` is `reached` |
| `bench validate autonomy --link flapping` (ARM-100) | — | the distribution per profile |

#### Acceptance criteria (each written as a failing test first)

- [ ] **Profile schema** (`tests/test_link_profiles.py`): each profile's parameters are bounded
  and seeded; the same seed gives the same flapping schedule; an unknown profile name fails fast.
- [ ] **Three-state journal**: `autonomy()` counts only `down` cycles in its denominator; a
  `degraded` cycle is neither online nor offline for autonomy and is counted by degraded-mode
  work.
- [ ] **Backward compatible**: the committed RR7 and RR7b captures give exactly today's values
  (autonomy 1.0 and 0, capacity as committed).
- [ ] **Untested stays "—"**: degraded-mode work is `None` when no cycle was degraded; carry
  integrity is `None` when nothing was staged.
- [ ] **Carry integrity**: a journal where a staged record is carried twice, or never, scores
  below 1.0, and the report names which records.
- [ ] **Flapping**: on a journal of alternating short windows, each down window is counted, and an
  implant that resumes work only after a long quiet period scores lower than one that resumes at
  once.
- [ ] **One-way**: an implant that can send but never hears an acknowledgement is reported
  `degraded`, not `reached`, and does not count its carry as delivered.
- [ ] **Substrate safety**: applying a profile to an interface outside the lab networks is refused
  (unit test on the pure command builder); the episode teardown clears the profile even when the
  driver raises (test with a failing stand-in).
- [ ] **Real captures, attached**: one `flapping` and one `one-way` episode at vanguard on the
  real terrain; the PR attaches the journals' measures and commits the two captures under
  `captures/` with their seeds.
- [ ] `ruff format --check`, `ruff check`, `pytest` clean; the lab smoke run passes.

#### Tasks (in order, each red then green)

1. Test the profile schema and seeded schedules. Then add the profiles (one file the scenarios
   reference) and a pure builder that turns a profile into the `tc` commands for one interface.
2. Test the three-state reduction and backward compatibility on the committed captures. Then
   extend `bench/autonomy.py` and `bench/capacity.py`; add degraded-mode work and carry integrity.
3. Test the substrate's refusal of non-lab interfaces and the teardown on failure. Then add the
   apply/clear step to `bench/run.py` around the `autonomy` driver.
4. Extend `lab/real/attacker/foothold_agent.py` to journal `link` per cycle and to mark each
   carried record with an id, so integrity can be checked. stdlib only.
5. Give the workstation image what `tc` needs (the network-admin capability on the lab container
   only, regenerated through `python -m bench compose`), and declare any new setting in
   `.env.example`.
6. Capture `flapping` and `one-way`; attach the measures; record the story in the backlog index.

#### Out of scope

- Degrading the guards' or patrols' links: today they read local files; their link matters once
  orders travel over hq, which ARM-103 prepares.
- Showing the new companions on the console (a follow-up, as ARM-98 was for autonomy).
- Making the implant better on bad links: this story measures; improving the agent is its own
  story once the numbers exist.
