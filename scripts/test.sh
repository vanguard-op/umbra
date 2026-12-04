#!/usr/bin/env bash
# Repo entry point for `pnpm test`: runs the Vitest suite of every workspace project that declares one.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
exec pnpm --recursive --if-present run test
