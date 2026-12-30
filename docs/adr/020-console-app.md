# ADR-020: The console becomes a Next.js app, replay first

- **Status:** accepted
- **Date:** 2026-12-30
- **Story:** ARM-17

## Context

ADR-019 gave us a standalone terrain map generated from the topology — the seed of the console.
The vision wants more: the attack and the defence unfolding over that map in real time, and
eventually a surface other people use. That calls for a real front-end, not SVG strings
concatenated in Python. Two questions had to be settled: the stack, and the order of work.

The data the console shows already exists as the bench's run artifacts (events, decisions,
ground truth) and will later be a live stream from the headquarters (`hq`, phase 2). So the
console can be built and deliver value now against finished runs, and bind to the live stream
once `hq` emits one.

## Options considered

**Stack.**

1. **Next.js (App Router) + React + TypeScript + Tailwind v4 (chosen).** One base for the live
   map and, later, a product/documentation surface. Its server side (route handlers, server
   components) reads the bench's run artifacts from disk directly — which is exactly the work
   the replay phase needs — and the same app binds a streaming client to `hq` later.
2. **Vite + React SPA.** Lighter for a purely internal real-time dashboard with no server
   runtime to manage. This was the recommendation on the table; the owner chose Next.js so the
   console can double as the product/docs shell and use server-side reads for replay. Recorded
   here as the considered alternative.
3. **Keep enhancing the generated static HTML.** Zero dependency, but it plateaus fast on
   interactivity and real-time, which is the whole point of what comes next.

**Types and transport.** The project's contracts are protobuf (`proto/`, `gen/`). The console's
types should come from there (buf + a TypeScript plugin) and, when `hq` streams, Connect as the
transport — one source of truth end to end. A runtime validator (Zod) belongs only at untrusted
boundaries (a file loaded at request time, a form), not duplicating the proto contract. For this
first story the only input is the lab's own `topology.json`, validated with a small Zod schema at
the filesystem boundary; the proto-generated client arrives with the streaming work.

**Order of work.** Build the console as a **replay** of finished runs now (load a run, scrub a
timeline, watch the map light up), which becomes *live* for free once `hq` streams — rather than
blocking the console on `hq`.

## Decision

A Next.js app lives in `console/`. The terrain map's layout (`src/lib/terrain.ts`) is a **pure**
module — types, the role palette, positions, links, sidecars — tested without a browser, and the
`TerrainMap` component renders it as inline SVG. The page is a server component that reads and
validates the lab's `topology.json` (the one source of truth, one directory up) and passes it to
the map, so the console never drifts from the terrain the bench runs. The generated static map
(`python -m bench view`, ADR-019) stays as the dependency-free snapshot for CI and the README; it
and the app share the same model and palette.

CI gains a `console` job: `npm ci`, lint, the Vitest render tests, and the production build (which
also type-checks).

## Consequences

- **Value now, live later.** The console is real and testable today against the model it will
  always use; replaying run artifacts is the next story, and the live stream binds to the same app
  once `hq` exists.
- **One source of truth for the terrain**, and a path to one for the data (proto + Connect).
- **A second toolchain** (Node/Next) enters the repo, with its own CI job and lockfile. Accepted:
  the console is a first-class part of the product, not a side script.
- **The map logic is written twice** for now — once in Python (the static snapshot) and once in
  TypeScript (the app). They are small and covered by tests on both sides; if they diverge in
  cost later, the static snapshot can be generated from the app instead.
- **Fonts and assets are local** (system font stack, no web-font fetch), so the app builds and
  renders without reaching the network, in keeping with the lab's sealed ethos.
