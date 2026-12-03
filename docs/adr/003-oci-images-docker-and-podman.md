# ADR-003: OCI images for Docker and Podman; the guard is a native service

- **Status:** accepted
- **Date:** 2026-12-03
- **Story:** ARM-1

## Context

Docker and Podman run the same OCI images. They differ in how they run them:

| | Docker | Podman |
|---|---|---|
| Architecture | a root daemon (`dockerd`) | no daemon; each container is a process |
| Rootless | possible, not the default | the default |
| Customer servers | common | native on RHEL, frequent in banks, government, hospitals |
| System services | daemon restart policy | systemd units (Quadlet) |
| Compose | `docker compose`, the reference | `podman compose`, mostly compatible |

For software **installed at a customer**, Podman has the edge: no permanent root
daemon and clean systemd integration. For **development and CI**, Docker is the
most widespread and best tooled.

## Options considered

1. **Docker only.** Cons: imposes a root daemon on customer servers; poorly
   accepted on RHEL.
2. **Podman only.** Cons: slows developers and CI for no gain in development.
3. **Engine-neutral OCI images.**

## Decision

Option 3.

- We ship standard OCI images, signed (cosign) with an SBOM, that run under Docker
  **and** Podman, as a non-root user inside the container.
- Development and CI use Docker by default; a Podman CI job is added before the
  first customer install.
- Customer installs: Podman recommended on Linux servers (rootless + Quadlet),
  Docker accepted; Kubernetes (Helm) for large accounts, k3s for the patrol
  appliance.
- **The guard is never a container.** It must see the kernel (eBPF, ETW, Endpoint
  Security): it ships as a native service (.deb/.rpm, .msi, .pkg). A privileged
  container would have the same power plus a layer of complexity.

## Consequences

- No engine-specific options in compose files.
- The Phase 0 lab already follows these rules (non-root user, internal networks);
  its behaviour under `podman compose` (fixed addresses, internal networks) is not
  verified yet.
