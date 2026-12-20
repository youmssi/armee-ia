# The patrol image. Build context is the agents/ workspace so the binary builds with the
# workspace's lockfile. The runtime carries only the patrol: it runs as a sidecar sharing
# the watched machine's network namespace (no capability — it reads the per-namespace,
# world-readable /proc/net/tcp) and reports a call home to a destination off the map.
FROM rust:1-bookworm AS build
WORKDIR /build
COPY . .
RUN cargo build --release -p patrol

FROM debian:12-slim
COPY --from=build /build/target/release/patrol /usr/local/bin/patrol
ENTRYPOINT ["patrol"]
