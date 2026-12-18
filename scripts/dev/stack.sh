#!/usr/bin/env bash
# One-command local stack for Umbra.
#
#   scripts/dev/stack.sh up            data, migrations, mail sink, Go proxy,
#                                      model gateway, shadow runtime, API
#   scripts/dev/stack.sh app [--build] emulator, APK install, launch
#   scripts/dev/stack.sh down          stop the stack, the emulator, data
#   scripts/dev/stack.sh logs          follow every stack log
#   scripts/dev/stack.sh status        health, ports, devices
#
# The Go proxy is only for local model access: it forwards to the OpenCode Go
# API with the key at UMBRA_OPENCODE_KEY (never printed or committed).
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
STATE="${UMBRA_DEV_STATE:-$HOME/.local/state/umbra/dev}"
AVD="${UMBRA_AVD:-Medium_Phone}"
APP_ID="app.umbra.umbra"
MOBILE="apps/mobile"
APK="$REPO/$MOBILE/build/app/outputs/flutter-apk/app-debug.apk"

log() { printf "\n== %s\n" "$*"; }

port_pid() {
  ss -ltnp 2>/dev/null | grep ":$1 " | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2 || true
}

kill_port() {
  local pid
  pid=$(port_pid "$1")
  if [[ -n "${pid:-}" ]]; then kill "$pid" 2>/dev/null || true; fi
}

key_file() {
  local candidate
  for candidate in "${UMBRA_OPENCODE_KEY:-}" \
    "$HOME/.local/share/opencode/files/scripts/umbra-dev/opencode.key" \
    "$HOME/.config/umbra/opencode.key"; do
    if [[ -n "$candidate" && -s "$candidate" ]]; then
      printf '%s' "$candidate"
      return 0
    fi
  done
  return 1
}

# --- up ---------------------------------------------------------------------

up() {
  cd "$REPO"
  mkdir -p "$STATE"

  log "data services"
  docker compose up -d --wait postgres redis

  log "migrations"
  ( set -a; source .env; set +a
    uv run alembic -c services/api/alembic.ini upgrade head >/dev/null )

  log "mail sink :1025"
  if [[ ! -f "$STATE/mail.crt" || ! -f "$STATE/mail.key" ]]; then
    openssl req -x509 -newkey rsa:2048 -nodes \
      -keyout "$STATE/mail.key" -out "$STATE/mail.crt" -days 3 \
      -subj '/CN=localhost' -addext 'subjectAltName=DNS:localhost,IP:127.0.0.1' 2>/dev/null
  fi
  cat > "$STATE/mail_sink.py" <<'PY'
import json
import os
import ssl
import threading
from aiosmtpd.controller import Controller

STATE = os.environ["UMBRA_DEV_STATE"]
OUT = os.environ.get("UMBRA_MAIL_SINK", "/tmp/opencode/umbra-mail.jsonl")


class Handler:
    async def handle_DATA(self, server, session, envelope):
        body = envelope.content.decode("utf-8", "replace")
        with open(OUT, "a") as handle:
            handle.write(
                json.dumps(
                    {"to": envelope.rcpt_tos, "from": envelope.mail_from, "body": body}
                )
                + "\n"
            )
        return "250 OK"


ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx.load_cert_chain(f"{STATE}/mail.crt", f"{STATE}/mail.key")
Controller(Handler(), hostname="127.0.0.1", port=1025, tls_context=ctx).start()
threading.Event().wait()
PY
  kill_port 1025
  ( UMBRA_DEV_STATE="$STATE" nohup uv run --with aiosmtpd \
      python "$STATE/mail_sink.py" >> "$STATE/mail_sink.log" 2>&1 & )

  local key
  if ! key=$(key_file); then
    echo "No OpenCode API key. Set UMBRA_OPENCODE_KEY to the key file." >&2
    exit 1
  fi
  cp "$key" "$STATE/oc_key"; chmod 600 "$STATE/oc_key"
  cp "$REPO/scripts/dev/go_proxy.py" "$STATE/go_proxy.py"

  log "Go proxy :8899"
  kill_port 8899
  ( OC_KEY_FILE="$STATE/oc_key" nohup uv run uvicorn go_proxy:app --app-dir "$STATE" \
      --host 127.0.0.1 --port 8899 >> "$STATE/go_proxy.log" 2>&1 & )

  # The proxy is the one component that dies with some session restarts and
  # every model call goes through it; keep it alive while the stack runs.
  cat > "$STATE/proxy_watchdog.sh" <<'WD'
#!/usr/bin/env bash
STATE="${UMBRA_DEV_STATE:-$HOME/.local/state/umbra/dev}"
while true; do
  if ! ss -ltn 2>/dev/null | grep -q '127.0.0.1:8899'; then
    printf '%s restarting go proxy\n' "$(date -Is)" >> "$STATE/go_proxy.log"
    ( OC_KEY_FILE="$STATE/oc_key" nohup uv run uvicorn go_proxy:app --app-dir "$STATE" \
        --host 127.0.0.1 --port 8899 >> "$STATE/go_proxy.log" 2>&1 & )
  fi
  sleep 15
done
WD
  chmod +x "$STATE/proxy_watchdog.sh"
  pkill -f "[p]roxy_watchdog.sh" 2>/dev/null || true
  UMBRA_DEV_STATE="$STATE" setsid nohup "$STATE/proxy_watchdog.sh" >/dev/null 2>&1 &

  log "model gateway :8001"
  cat > "$STATE/gateway_env.sh" <<'EOF'
export MODEL_GATEWAY_ENVIRONMENT=development
export MODEL_GATEWAY_PROVIDER_NAME=opencode-go
export MODEL_GATEWAY_PROVIDER_BASE_URL=http://127.0.0.1:8899
export MODEL_GATEWAY_PROVIDER_API_KEY=local-proxy
export MODEL_GATEWAY_CAPABILITY_PINS='{"generation":{"provider":"opencode-go","model_version":"muse-ember-1.1","input_micros_per_million_tokens":120000,"output_micros_per_million_tokens":480000,"requests_per_minute":120,"timeout_seconds":90,"max_retries":1,"retry_backoff_seconds":0.5},"classification":{"provider":"opencode-go","model_version":"muse-ember-1.1","input_micros_per_million_tokens":120000,"output_micros_per_million_tokens":480000,"requests_per_minute":120,"timeout_seconds":90,"max_retries":1,"retry_backoff_seconds":0.5},"embedding":{"provider":"opencode-go","model_version":"text-embedding-3-small","input_micros_per_million_tokens":20000,"output_micros_per_million_tokens":0,"requests_per_minute":120,"timeout_seconds":60,"max_retries":1,"retry_backoff_seconds":0.5}}'
EOF
  kill_port 8001
  ( source "$STATE/gateway_env.sh"
    nohup uv run uvicorn model_gateway.app:app --app-dir services/model-gateway/src \
      --host 127.0.0.1 --port 8001 >> "$STATE/gateway.log" 2>&1 & )

  log "shadow runtime :8081"
  cat > "$STATE/runtime_env.sh" <<'EOF'
export REDIS_URL=redis://127.0.0.1:56379/0
export MODEL_GATEWAY_URL=http://127.0.0.1:8001
export MEMORY_SERVICE_URL=http://127.0.0.1:8000
export POLICY_ENGINE_URL=http://127.0.0.1:8000
export CONVERSATION_SERVICE_URL=http://127.0.0.1:8000
export SAFETY_SERVICE_URL=http://127.0.0.1:8000
export PORT=8081
export SERVICE_TIMEOUT_SECONDS=60
# Muse Ember spends part of its budget reasoning; 1024 can empty before content.
export MAX_OUTPUT_TOKENS=4096
export CAPABILITY_PINS='{"conversation":{"provider":"opencode-go","model_version":"muse-ember-1.1","temperature":0.2,"top_p":0.95,"seed":7},"memory_extraction":{"provider":"opencode-go","model_version":"muse-ember-1.1","temperature":0.0,"top_p":1.0,"seed":7},"action_planning":{"provider":"opencode-go","model_version":"muse-ember-1.1","temperature":0.1,"top_p":1.0,"seed":7},"tone":{"provider":"opencode-go","model_version":"muse-ember-1.1","temperature":0.2,"top_p":1.0,"seed":7}}'
EOF
  kill_port 8081
  ( source "$STATE/runtime_env.sh"
    nohup uv run uvicorn shadow_runtime.app:app --app-dir services/shadow-runtime/src \
      --host 127.0.0.1 --port 8081 >> "$STATE/runtime.log" 2>&1 & )

  log "API :8000"
  cat > "$STATE/api_env.sh" <<'EOF'
export SHADOW_RUNTIME_URL=http://127.0.0.1:8081
export SHADOW_MODEL_VERSION=muse-ember-1.1
export MEMORY_MODEL_GATEWAY_URL=http://127.0.0.1:8001
export MEMORY_EMBEDDING_MODEL_VERSION=text-embedding-3-small
export MEMORY_EMBEDDING_DIMENSIONS=1536
export SAFETY_MODEL_GATEWAY_URL=http://127.0.0.1:8001
export SAFETY_CLASSIFICATION_MODEL_VERSION=muse-ember-1.1
export SMTP_URL=smtp://127.0.0.1:1025
EOF
  kill_port 8000
  ( set -a; source .env; source "$STATE/api_env.sh"; export SSL_CERT_FILE="$STATE/mail.crt"; set +a
    nohup uv run uvicorn app.main:app --app-dir services/api --host 0.0.0.0 --port 8000 \
      >> "$STATE/api.log" 2>&1 & )

  log "health"
  local i
  for i in $(seq 1 60); do
    if curl -sf http://127.0.0.1:8000/health >/dev/null \
      && curl -sf http://127.0.0.1:8001/health >/dev/null \
      && curl -sf http://127.0.0.1:8081/health >/dev/null; then
      break
    fi
    sleep 1
  done
  curl -s http://127.0.0.1:8000/health || { echo "API did not start; see $STATE/api.log" >&2; exit 1; }
  echo
  echo "API     http://127.0.0.1:8000"
  echo "Gateway http://127.0.0.1:8001"
  echo "Runtime http://127.0.0.1:8081"
  echo "Logs    $STATE"
}

# --- app --------------------------------------------------------------------

emulator() {
  mkdir -p "$STATE"
  if ! adb devices | grep -q 'emulator-.*device'; then
    log "emulator"
    rm -f "$HOME/.android/avd/$AVD.avd/"*.lock 2>/dev/null || true
    local window=""
    if [[ -z "${DISPLAY:-}" || "${UMBRA_HEADLESS:-0}" == "1" ]]; then window="-no-window"; fi
    nohup "$HOME/Android/Sdk/emulator/emulator" -avd "$AVD" -no-snapshot-load \
      -gpu swiftshader_indirect $window > "$STATE/emulator.log" 2>&1 &
    adb wait-for-device
    local i
    for i in $(seq 1 90); do
      [[ "$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" == "1" ]] && break
      sleep 2
    done
  fi
  adb shell settings put secure lockscreen.disabled 1 >/dev/null 2>&1 || true
  adb shell input keyevent 224 >/dev/null 2>&1 || true
  adb reverse tcp:8000 tcp:8000 >/dev/null 2>&1 || true
}

app() {
  cd "$REPO"
  emulator
  if [[ "${1:-}" == "--build" ]]; then
    log "build APK"
    ( cd "$MOBILE" && flutter build apk --debug \
      --dart-define=UMBRA_CONFIG='{"environment":"development","apiBaseUrl":"http://127.0.0.1:8000","telemetryKey":""}' )
  fi
  if [[ -f "$APK" ]]; then adb install -r "$APK" >/dev/null 2>&1 || true; fi
  adb shell am force-stop "$APP_ID" >/dev/null 2>&1 || true
  adb shell am start -n "$APP_ID/.MainActivity" >/dev/null 2>&1 || true
  echo "app launched on $(adb devices | grep 'emulator-.*device' | cut -f1)"
}

# --- down / logs / status ---------------------------------------------------

down() {
  local port
  for port in 8000 8001 8081 8899 1025; do kill_port "$port"; done
  pkill -f "[p]roxy_watchdog.sh" 2>/dev/null || true
  adb emu kill >/dev/null 2>&1 || true
  cd "$REPO" && docker compose down
  echo "stopped"
}

logs() {
  shopt -s nullglob
  local files=("$STATE"/*.log)
  if [[ ${#files[@]} -eq 0 ]]; then
    echo "No logs in $STATE. Run: make up" >&2
    exit 1
  fi
  tail -n 20 -F "${files[@]}"
}

status() {
  printf 'API     '; curl -fsS -m 3 http://127.0.0.1:8000/health || printf 'down'; echo
  printf 'Gateway '; curl -fsS -m 3 http://127.0.0.1:8001/health || printf 'down'; echo
  printf 'Runtime '; curl -fsS -m 3 http://127.0.0.1:8081/health || printf 'down'; echo
  printf 'Proxy   '; curl -fsS -m 3 -o /dev/null -w '%{http_code}' http://127.0.0.1:8899/docs || printf 'down'; echo
  echo "ports:"
  ss -ltn 2>/dev/null | grep -E ':(8000|8001|8081|8899|1025) ' | awk '{print "  " $4}' || true
  echo "devices:"
  adb devices | tail -n +2 | sed 's/^/  /'
}

case "${1:-}" in
  up) shift; up "$@" ;;
  app) shift; app "$@" ;;
  down) shift; down "$@" ;;
  logs) shift; logs "$@" ;;
  status) shift; status "$@" ;;
  *) echo "usage: stack.sh <up|app [--build]|down|logs|status>" >&2; exit 2 ;;
esac