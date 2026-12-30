#!/usr/bin/env bash
# Fail-closed GPU check in a container with no external network namespace.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${SGLANG_IMAGE:?Set the preloaded AMD SGLang image repo@sha256:digest}"
: "${BUNDLE_PATH:?Set the staged offline bundle directory}"
[[ "$SGLANG_IMAGE" =~ @sha256:[0-9a-f]{64}$ ]] || { echo "Use a digest-pinned image" >&2; exit 2; }
BUNDLE_PATH="$(realpath "$BUNDLE_PATH")"
image_digest="${SGLANG_IMAGE##*@}"
python3 - "$BUNDLE_PATH" "$image_digest" <<'PY'
import sys
from skillbox.bundle import verify_bundle
from pathlib import Path
lock=verify_bundle(Path(sys.argv[1]),real=True)
if lock.get("image_digest") != sys.argv[2]:
    raise SystemExit("Bundle image digest must match the requested image")
PY
docker image inspect "$SGLANG_IMAGE" >/dev/null
docker run --rm --pull never --network none --ipc=host \
  --device=/dev/kfd --device=/dev/dri --group-add video \
  -v "$PWD:/app:ro" -v "$BUNDLE_PATH:/bundle:ro" -w /app \
  --entrypoint /bin/bash "$SGLANG_IMAGE" scripts/start.sh --bundle /bundle --check "$@"
