#!/usr/bin/env bash
# Repo entry point for `pnpm dev`: builds the generated design tokens, then starts every web client
# that declares a dev script, in parallel.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
pnpm --filter "./packages/design" --if-present run build
exec pnpm --parallel --if-present --filter "./apps/*" run dev
