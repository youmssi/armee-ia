# ADR-007: Documentation site with Fumadocs, API reference with Scalar

- **Status:** accepted; its "no documentation tooling enters this repository" consequence is
  amended by ADR-035, which adds a team handbook site here
- **Date:** 2026-12-03
- **Story:** ARM-1

## Context

Markdown in the repository is enough for contributors. Customers, integrators and
researchers need a documentation site: guides (install a guard, enrol a machine,
read a bench report), the doctrine, and a reference for the `hq` REST API. The
API is described by an OpenAPI contract generated from `hq` (ADR-001), from
Phase 2.

## Options considered

1. **Docusaurus.** Mature, but React-only theming and a heavier build; API
   reference needs a third-party plugin.
2. **Fumadocs.** Next.js and MDX, fast, typed content, built-in search, clean
   default design; the clients repository is already a TypeScript workspace.
3. **Scalar alone.** Excellent interactive API reference from OpenAPI, but not a
   guide site.
4. **Fumadocs for guides, Scalar for the API reference.**

## Decision

Option 4.

- The site is a Fumadocs app in `armee-ia-clients` (`apps/docs`), next to the web
  console and the mobile app, sharing the same toolchain and design tokens.
- Content stays where it is owned: guides that describe the army live in this
  repository and are pulled into the site at build time; the site adds no copy of
  them.
- The API reference is rendered by Scalar from the OpenAPI contract that `hq`
  publishes, embedded as a page of the site.
- Until the site exists, the Markdown in this repository is the documentation.

## Consequences

- No documentation tooling enters this repository.
- The site starts with the clients repository (Phase 6) or earlier if the first
  customer pilot needs it; the API reference appears when `hq` publishes its
  contract (Phase 2).
