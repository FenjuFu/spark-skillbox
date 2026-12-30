#!/usr/bin/env bash
# Deliberate registry-side operation; never runs on the offline judge host.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${SKILLHUB_NAMESPACE:?Set the personal SkillHub namespace}"
: "${SKILLHUB_TOKEN:?Set the encrypted/temporary SkillHub Token}"
registry='https://skill.xfyun.cn'
if [[ ! "$SKILLHUB_NAMESPACE" =~ ^usr-[a-z0-9-]+$ ]]; then
  echo "Refusing to publish outside a personal usr-* namespace." >&2
  exit 2
fi
mode="${1:-}"
selected="${2:-all}"
case "$selected" in all|action-items|csv-summary|document-search|text-stats) ;; *) echo "Invalid selected skill"; exit 2;; esac
skillhub whoami --registry "$registry" --json >/dev/null 2>&1 || {
  echo "SkillHub authentication check failed; no upload attempted." >&2
  exit 3
}
case "$mode" in
  publish)
    # No force, no retry and no public logs containing registry credentials or private identity.
    temp="$(mktemp -d)"
    trap 'rm -rf "$temp"' EXIT
    python3 scripts/pack-skills.py --dest "$temp" >/dev/null
    errors=0
    for name in action-items csv-summary document-search text-stats; do
      [[ "$selected" == all || "$selected" == "$name" ]] || continue
      if skillhub publish "$temp/$name-0.2.0.zip" --namespace "$SKILLHUB_NAMESPACE" \
        --visibility private --registry "$registry" --changelog "Pre-competition v0.2.0" \
        --json >"$temp/$name-result.json" 2>"$temp/$name-error.log"; then
        echo "$name: CLI submission accepted (review/publication NOT yet confirmed)."
      else
        echo "$name: submission failed or already exists; inspect SkillHub review page before retrying." >&2
        errors=1
      fi
    done
    exit "$errors"
    ;;
  verify)
    [[ "$selected" == all ]] || { echo "Installation verification always covers all four skills."; exit 2; }
    temp="$(mktemp -d)"
    trap 'rm -rf "$temp"' EXIT
    python3 -m skillbox.bundle install-skills --namespace "$SKILLHUB_NAMESPACE" \
      --registry "$registry" --dest "$temp/installed" >"$temp/install.log" 2>&1 || {
        echo "Registry installation and provenance verification failed; check approval and exact version." >&2
        exit 4
      }
    python3 -m skillbox.bundle stage --skills "$temp/installed" --require-registry --dest "$temp/bundle" >"$temp/stage.log"
    python3 -m skillbox.bundle verify --bundle "$temp/bundle" --require-registry >"$temp/verify.log"
    bash scripts/start.sh --mock --bundle "$temp/bundle" --require-registry --check >"$temp/check.log" || {
      echo "Installed skill bundle check failed." >&2
      exit 5
    }
    echo "All four packages installed from SkillHub; verified registry provenance and offline mock task."
    ;;
  *) echo "Usage: $0 publish [all|skill-name] OR verify all" >&2; exit 2;;
esac
