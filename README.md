# Spark SkillBox

A local-first, skill-augmented workspace agent for Build on SGLang 2027. Personal developer team project, not an official iFLYTEK product.

**Status:** pre-competition baseline (2026-12-30). Mock and HTTP protocol tests only; real Spark-X2.6 inference on AMD ROCm is pending. This is not a competition submission or a scored model benchmark.

## What runs

- Local web interface and CLI; no runtime pip/npm dependencies for the harness.
- SGLang OpenAI-compatible chat adapter (loopback only; no external API fallback).
- Four deterministic workspace skills: CSV summary, document search, text statistics, Markdown action items.
- SkillHub-compatible `SKILL.md` packages, installed-directory discovery, CLI metadata provenance, and explicit allowlisted handlers.
- Controlled with/without-skill evaluation over 12 synthetic tasks; latency, reported token usage and per-task traces.
- No shell execution of downloaded packages, no arbitrary network access, no workspace path traversal.

## Offline smoke test

Python 3.10+ required. All assets and fixture files are local.

```bash
python3 -m unittest discover -s tests -v
python3 -m skillbox.cli --backend mock eval --out runs/mock.json
bash scripts/start.sh --mock
# open http://127.0.0.1:8080
```

Mock is a rule-based protocol stub, not a model; a mock pass rate only tests wiring, not Skill uplift.

## Real SGLang

On the competition-provided ROCm/SGLang image, stage the full local checkpoint and dependencies **before** disconnecting the internet. Confirm the image supports Spark-X2.6 architecture and ROCm target; this is untested here. Model docs: [4B](https://huggingface.co/XHToken/Spark-X2.6-4B), [1.7B](https://huggingface.co/XHToken/Spark-X2.6-1.7B). The upstream examples use Spark-specific template/parser options, so inspect the official SGLang build and model files; the starter uses JSON-in-text planning instead of native tool-call parsing. No CUDA image is assumed.

```bash
export MODEL_PATH=/absolute/local/path/Spark-X2.6-4B
export MODEL_NAME=spark2.6
bash scripts/start.sh
# Or with your verified running server:
bash scripts/start.sh --existing-server
python3 -m skillbox.cli --backend sglang --model spark2.6 eval --out runs/4b.json
```

Run 1.7B and 4B sequentially with identical task set, prompt strategy, decoding settings, and max steps; save separate reports. The no-skill arm has no tool access, so this is a capability-ablation, not a claim of training improvement. Wall latency includes model and tool work. Missing usage is null, not zero. Review string checks before treating them as robust semantic scoring.

## SkillHub integration

Each `skills/<name>/SKILL.md` uses the standard package shape. [SkillHub CLI docs](https://github.com/iflytek/skillhub/blob/main/docs/skillhub/en/guide/cli.md) document custom directories and installed metadata:

```bash
# Optional staging step: only after these packages are published to your namespace.
# Requires a previously installed/authenticated SkillHub CLI and network/local registry.
skillhub install team/csv-summary --version 0.1.0 --dir ./installed-skills
# Runtime discovery is offline. Only known built-in names have executable handlers:
python3 -m skillbox.cli --backend mock --skill-dir ./installed-skills skills
python3 -m skillbox.cli --backend mock --skill-dir ./installed-skills run "Compute sum revenue in sales.csv"
```

The package names above are examples, not published coordinates. Live registry publishing/install is not yet tested; bundle execution and CLI metadata fixture are tested. Third-party SKILL.md prose is not executed; only fixed handler schemas are sent to the model.

## Repository map

- `skillbox/`: model adapters, local skills, bounded Agent loop, CLI, evaluation, local HTTP server
- `skills/`: publishable SkillHub-style package metadata
- `fixtures/`: fully synthetic evaluation data + 12 tasks
- `scripts/start.sh`: offline launch command
- `web/`: local UI
- `tests/`: deterministic unit/protocol checks
- `docs/BASELINE.md`: pre-competition inventory and next steps

See [competition rules](https://datawhalechina.github.io/zero-to-sglang/ch/hackathon/rules.html). All code in this baseline predates the build week; later evaluated additions must be reported separately.
