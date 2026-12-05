#!/usr/bin/env bash
# Regenerate the contract stubs from proto/. Requires buf (https://buf.build).
# Python stubs are committed; Go and Rust are generated to prove the contract
# compiles for them and left in gen/ (git-ignored) until those units exist.
set -euo pipefail
cd "$(dirname "$0")/.."
buf lint proto
buf generate proto
echo "Generated into gen/. Commit gen/python; gen/go and gen/rust are ignored."
