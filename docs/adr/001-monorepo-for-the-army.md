# ADR-001: One repository for the army; clients in their own repository

- **Status:** accepted
- **Date:** 2026-12-03
- **Story:** ARM-1

## Context

The system mixes Rust (agents), Go (`hq`), Python (`general`, lab, bench) and
TypeScript (console, mobile). Agents, `hq` and `general` share contracts and are
validated together by one bench: a change to the guard can lower a score that
also depends on the colonel. The team starts with four people.

The clients are different: another toolchain (pnpm, Next.js, React Native), app
store releases, possibly other contributors, and they only need the published
`hq` API. The detection code is the company's core asset and should not be
visible to every frontend contributor.

## Options considered

1. **Everything in one repository.** Pros: atomic changes everywhere. Cons:
   client contributors see the detection code; one CI for very different stacks.
2. **One repository per unit.** Pros: strict isolation. Cons: every contract
   change needs synchronised PRs across repositories; the bench can no longer
   validate one consistent version of the army.
3. **The army in one repository, the clients in another.** Pros: the coupled
   parts stay together and are benched together; clients consume a published
   contract, exactly as the playbook's backend/frontend flow expects. Cons: an
   API change and its screen are two PRs (same branch name, producer first).

## Decision

Option 3. `armee-ia` holds the agents, `hq`, `general`, `proto/`, the lab, the
bench and the doctrine. `armee-ia-clients` (pnpm workspace: web console, mobile
app, client generated from the `hq` OpenAPI) is created when its first story
starts (Phase 6), not before.

A monorepo is a source layout, not a runtime: each unit is built and deployed on
its own, so the repository's size never reaches production.

## Consequences

- A contract change and every in-repo use of it land in one PR.
- CI runs only the jobs for what changed, plus the bench before merge.
- Datasets and model weights never enter git (Hugging Face or object storage).
- Revisit if CI exceeds 20 minutes (Bazel or Pants) or if a unit gains its own team.
