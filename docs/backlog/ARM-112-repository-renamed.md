### ARM-112 — The repository is youmssi/shu

**Type:** chore  ·  **Repos:** shu  ·
**Dependencies:** ARM-108, ARM-110 — merged  ·  **Size:** S

#### Why

The owner renamed the GitHub repository from `youmssi/armee-ia` to `youmssi/shu` on
1 January 2027. GitHub redirects the old addresses, but the Go module path, the clone commands,
the badges and the handbook links still named the old one.

#### Decision

- The Go module is `github.com/youmssi/shu`; `hq` imports follow.
- Every link, clone command, folder name and story header that named the repository now says
  `youmssi/shu` / `shu`.
- **Kept:** `armee-ia-clients`, the clients repository, which was not renamed; the stories that
  record the rename (ARM-108, ARM-110); and the `go_package` option of both contracts, because
  `buf breaking` treats a changed `go_package` as a contract break. It changes with the next
  contract version.

#### Acceptance criteria

- [x] `go build ./...` and `go test ./...` pass on the new module path.
- [x] No link or command outside the contracts and the rename stories names `youmssi/armee-ia`.
- [x] ruff, `python -m pytest -q` and `mkdocs build --strict` pass.

#### Out of scope

- Renaming the clients repository.
- A new contract version (to move `go_package`, and to drop the frozen `armee.v1`).
