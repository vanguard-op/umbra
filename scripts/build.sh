#!/usr/bin/env bash
# Repo entry point for `pnpm build`: builds every workspace project that declares a build script,
# in workspace dependency order so generated design tokens exist before their consumers.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
exec pnpm --recursive --if-present run build
