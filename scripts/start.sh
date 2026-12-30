#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_DATASETS_OFFLINE=1
if [[ "${1:-}" == "--mock" ]]; then
  exec python3 -m skillbox.cli --backend mock serve --port "${WEB_PORT:-8080}"
fi
if [[ "${1:-}" == "--existing-server" ]]; then
  exec python3 -m skillbox.cli --backend sglang --model "${MODEL_NAME:-spark2.6}" --endpoint "${SGLANG_ENDPOINT:-http://127.0.0.1:30000/v1}" serve --port "${WEB_PORT:-8080}"
fi
: "${MODEL_PATH:?Set MODEL_PATH to a staged local Spark-X2.6 checkpoint directory}"
[[ -d "$MODEL_PATH" ]] || { echo "Missing local model directory" >&2; exit 1; }
SERVER_PORT="${SERVER_PORT:-30000}"
python3 -m sglang.launch_server --model-path "$MODEL_PATH" --served-model-name "${MODEL_NAME:-spark2.6}" --context-length "${CONTEXT_LENGTH:-8192}" --host 127.0.0.1 --port "$SERVER_PORT" &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT INT TERM
python3 - "$SERVER_PORT" "$pid" <<'PY'
import os,sys,time,urllib.request
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
for _ in range(300):
    try:
        os.kill(int(sys.argv[2]),0)
        with opener.open(f"http://127.0.0.1:{sys.argv[1]}/health",timeout=1) as r:
            if r.status==200: break
    except (OSError,ValueError): pass
    time.sleep(2)
else: raise SystemExit("SGLang health check timed out")
PY
python3 -m skillbox.cli --backend sglang --model "${MODEL_NAME:-spark2.6}" --endpoint "http://127.0.0.1:$SERVER_PORT/v1" serve --port "${WEB_PORT:-8080}"
