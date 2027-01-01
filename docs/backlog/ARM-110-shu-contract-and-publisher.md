### ARM-110 — The contract speaks shù, and the repository names its publisher

**Type:** chore  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-108 (product named shù) — merged  ·  **Size:** S

#### Why

ARM-108 kept the wire contract under the former name, `armee.v1`, and the repository said nothing
about who publishes shù or where its site is. The owner wants the new name and the company's
details everywhere in the code base.

#### Decision

- **A `shu.v1` contract, added beside `armee.v1`.** `proto/shu/v1/` holds the same two messages
  (report, signed envelope) under package `shu.v1`; the Python stubs are generated into
  `gen/python/shu/`, and the signing library and its tests use them. The contract rule is
  additive only and `buf breaking` enforces it, so `proto/armee/v1/` stays unchanged, marked
  deprecated, used by nothing. Deleting it is a breaking change and gets its own story.
- **Publisher and site.** shù is a product of MRVIN100 (legal entity MRVIN100 SARLU, Conakry).
  The README, the handbook, `SECURITY.md`, `pyproject.toml` (authors, homepage) and the hand-off
  document name MRVIN100, the site `shù.mrvin100.de` (written `https://xn--sh-pka.mrvin100.de`
  where a tool needs ASCII) and the contact `contact@mrvin100.de`.
- **Still kept:** the GitHub repository name, the Go module path and the links built on them,
  until the repository is renamed on GitHub. The `go_package` of `shu.v1` follows the module path.

#### Acceptance criteria

- [x] `buf lint proto` and `buf breaking` against `develop` pass; the committed stubs equal what
      `buf generate` writes.
- [x] No Python code imports `armee.v1`; the signing tests pass on `shu.v1`.
- [x] README, handbook, security policy and package metadata name MRVIN100, the site and the
      contact address.
- [x] `ruff`, `python -m pytest -q` and `mkdocs build --strict` pass.

#### Out of scope

- Removing `proto/armee/v1/` (a contract break).
- Renaming the GitHub repository, then the Go module path and links.
