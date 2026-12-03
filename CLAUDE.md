# Armée IA — Claude Code instructions

@AGENTS.md

## Claude-specific

- Start every task by reading `AGENTS.md`, the story, and the guides in
  `docs/engineering/` that apply. Check dependencies are merged before coding.
- Follow each language's formatter and linter as the style authority:
  `ruff format` / `ruff check` (Python, 100 columns), `gofmt` / `golangci-lint`
  (Go), `rustfmt` / `clippy` (Rust).
- Python: type hints on public functions, `dataclass` for plain records, stdlib
  only inside `lab/` containers. Go: small interfaces owned by the consumer,
  errors wrapped with context. Rust: no `unsafe` without a comment explaining why,
  no `unwrap()` outside tests.
- Commit with the repository owner's identity; never add a tool attribution
  line, a "generated with" footer, or a co-author trailer.
- If a PR or comment tool appends a tool footer automatically, remove it by
  editing the PR body afterwards.
- When a story has an `[INTERACTIVE STEP]`, stop and present the options.
