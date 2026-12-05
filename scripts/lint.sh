#!/usr/bin/env bash
# Repo entry point for `pnpm lint`: runs each workspace project's lint script. Those scripts are the
# TypeScript compiler (`tsc --noEmit`), with the app workspaces also running the design-token audit;
# the repository does not use ESLint (ADR-002).
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
exec pnpm --recursive --if-present run lint
