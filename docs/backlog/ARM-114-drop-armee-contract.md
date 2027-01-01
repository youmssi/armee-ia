### ARM-114 — The old armee.v1 contract is removed

**Type:** chore  ·  **Repos:** shu  ·
**Dependencies:** ARM-110, ARM-112 — merged  ·  **Size:** S

#### Why

ARM-110 added `shu.v1` and kept `armee.v1` frozen, unused, so no published contract would break.
It was the last trace of the former name. Nothing is deployed to a customer yet, and the owner
chose on 1 January 2027 to remove it, accepting one contract break.

#### Decision

- `proto/armee/v1/` and `gen/python/armee/` are deleted.
- `shu.v1`'s `go_package` becomes `github.com/youmssi/shu/gen/go/shu/v1`, following the module
  path (ARM-112); its Python stubs are regenerated.
- `buf breaking` against `develop` fails on this change only, as accepted by the owner; from the
  next change on, it guards `shu.v1` again.

#### Acceptance criteria

- [x] No file outside the backlog names `armee.v1` or `armee/v1`.
- [x] `buf lint` passes; the committed stubs equal what `buf generate` writes.
- [x] ruff, `python -m pytest -q` and `mkdocs build --strict` pass.
