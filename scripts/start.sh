#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_DATASETS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
unset http_proxy https_proxy all_proxy HTTP_PROXY HTTPS_PROXY ALL_PROXY
usage() { echo "Usage: scripts/start.sh [--mock|--existing-server] [--bundle PATH] [--require-registry] [--check]"; }
mode=real
check=0
bundle=""
registry=0
while (( $# )); do
  case "$1" in
    --mock) mode=mock ;;
    --existing-server) mode=existing ;;
    --bundle) shift; bundle="${1:?Missing bundle path}" ;;
    --require-registry) registry=1 ;;
    --check) check=1 ;;
    --help) usage; exit 0 ;;
    *) usage >&2; exit 2 ;;
  esac
  shift
done
args=()
if [[ -n "$bundle" ]]; then
  verify=(--bundle "$bundle")
  [[ "$mode" != real ]] || verify+=(--real)
  (( ! registry )) || verify+=(--require-registry)
  python3 -m skillbox.bundle verify "${verify[@]}"
  bundle="$(realpath "$bundle")"
  args+=(--skills-only --skill-dir "$bundle/skills")
  if [[ "$mode" == real ]]; then
    MODEL_PATH="$bundle/model"
  fi
elif (( registry )); then
  echo "--require-registry requires --bundle" >&2; exit 2
fi
action=(serve --port "${WEB_PORT:-8080}")
(( ! check )) || action=(check)
if [[ "$mode" == mock ]]; then
  exec python3 -m skillbox.cli --backend mock "${args[@]}" "${action[@]}"
fi
MODEL_NAME="${MODEL_NAME:-spark2.6}"
SERVER_PORT="${SERVER_PORT:-30000}"
PROTOCOL="${SPARK_PROTOCOL:-native}"
THINKING="${SPARK_THINKING:-off}"
endpoint="http://127.0.0.1:$SERVER_PORT/v1"
if [[ "$mode" == existing ]]; then
  endpoint="${SGLANG_ENDPOINT:-$endpoint}"
  exec python3 -m skillbox.cli --backend sglang --model "$MODEL_NAME" --endpoint "$endpoint" --protocol "$PROTOCOL" --thinking "$THINKING" "${args[@]}" "${action[@]}"
fi
: "${MODEL_PATH:?Set MODEL_PATH to a local Spark-X2.6 checkpoint, or use --bundle}"
MODEL_PATH="$(realpath "$MODEL_PATH")"
python3 - "$MODEL_PATH" <<'PY'
import sys
from pathlib import Path
from skillbox.bundle import check_model
check_model(Path(sys.argv[1]))
PY
# Probe registered CLI options. An incompatible image must fail visibly, never download or silently fall back.
helptext="$(python3 -m sglang.launch_server --help 2>&1)" || { echo "$helptext" >&2; exit 1; }
for flag in --chat-template --tool-call-parser --reasoning-parser --mem-fraction-static --tp-size; do
  grep -q -- "$flag" <<<"$helptext" || { echo "SGLang image missing $flag" >&2; exit 1; }
done
# Spark's official parser/template options; actual ROCm architecture support is validated by launch + check.
python3 -m sglang.launch_server --model-path "$MODEL_PATH" --served-model-name "$MODEL_NAME" \
  --chat-template "$MODEL_PATH/chat_template.jinja" --tool-call-parser spark25 --reasoning-parser qwen3 \
  --tp-size 1 --mem-fraction-static "${MEM_FRACTION_STATIC:-0.8}" --context-length "${CONTEXT_LENGTH:-8192}" \
  --host 127.0.0.1 --port "$SERVER_PORT" &
pid=$!
cleanup() { kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true; }
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
python3 - "$SERVER_PORT" "$pid" "$MODEL_NAME" "${STARTUP_TIMEOUT:-600}" <<'PY'
import json, os, sys, time, urllib.request
from skillbox.core import NoRedirect
port, pid, name, timeout = sys.argv[1:]
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
deadline = time.monotonic()+int(timeout)
while time.monotonic() < deadline:
    try:
        os.kill(int(pid), 0)
    except ProcessLookupError:
        raise SystemExit("SGLang exited before readiness; inspect server log for model/parser compatibility")
    try:
        with opener.open(f"http://127.0.0.1:{port}/health", timeout=2) as r:
            healthy = r.status == 200
        with opener.open(f"http://127.0.0.1:{port}/v1/models", timeout=2) as r:
            models = json.load(r)
        if healthy and any(x.get("id")==name for x in models.get("data", [])):
            break
    except (OSError, ValueError):
        pass
    time.sleep(2)
else:
    raise SystemExit("SGLang did not serve the requested local model before timeout")
PY
# No fallback to mock or outside network. Check mode validates native model -> skill -> actual answer.
python3 -m skillbox.cli --backend sglang --model "$MODEL_NAME" --endpoint "$endpoint" --protocol "$PROTOCOL" --thinking "$THINKING" "${args[@]}" "${action[@]}"
