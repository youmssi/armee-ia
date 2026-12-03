# ADR-006: Engineering docs in English, doctrine in French

- **Status:** accepted
- **Date:** 2026-12-03
- **Story:** ARM-1

## Context

Commits and code are in English (engineering playbook). The design dossier and
the doctrine come from Sun Tzu's *Art of War* in Joseph-Marie Amiot's French
translation (1772), whose wording carries the meaning of each principle.

## Options considered

1. **All French.** Cons: diverges from the playbook; harder for international
   contributors and researchers.
2. **All English.** Cons: translating Amiot's quotes loses the source wording.
3. **English for engineering, French for the doctrine.**

## Decision

Option 3. Code, commits, comments, `AGENTS.md`, `CONTRIBUTING.md`, ADRs and
stories are in English. The doctrine (`doctrine/`), its principle names and the
bench reports stay in French, quoting Amiot.

## Consequences

- Identifiers in code are English; principle ids stay ASCII (`le_ciel`,
  `sans_forme`) so they work in every language.
- A French product documentation may follow for French-speaking customers.
