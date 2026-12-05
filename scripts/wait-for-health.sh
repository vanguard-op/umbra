#!/usr/bin/env bash
# Wait until an HTTP endpoint answers successfully.
#
# CI uses this to gate the Compose-backed acceptance suite on the API health
# endpoint. It polls the endpoint instead of sleeping for a fixed interval, so a
# slow first migration or a cold container does not turn into a flaky run.
#
# Usage: scripts/wait-for-health.sh <url> [max-seconds]
set -euo pipefail

url="${1:?usage: wait-for-health.sh <url> [max-seconds]}"
max_seconds="${2:-180}"

# --retry-all-errors makes curl retry a refused connection and a 503 alike;
# --fail turns any non-2xx response into a non-zero exit so the wait ends only
# when the endpoint reports healthy.
curl \
  --fail \
  --silent \
  --show-error \
  --retry 180 \
  --retry-delay 1 \
  --retry-max-time "${max_seconds}" \
  --retry-all-errors \
  "${url}" >/dev/null

echo "healthy: ${url}"
