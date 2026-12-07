# The guard image. Build context is the agents/ workspace so the binary builds with
# the workspace's lockfile. The runtime carries only the guard and nftables; the guard
# runs as a sidecar sharing the protected machine's network namespace, with NET_ADMIN,
# and reconciles that namespace's packet filter to the isolation order.
FROM rust:1-bookworm AS build
WORKDIR /build
COPY . .
RUN cargo build --release -p guard

FROM debian:12-slim
RUN apt-get update \
    && apt-get install -y --no-install-recommends nftables \
    && rm -rf /var/lib/apt/lists/*
COPY --from=build /build/target/release/guard /usr/local/bin/guard
ENTRYPOINT ["guard"]
