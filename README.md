# Spark SkillBox

A local-first, skill-augmented workspace agent for Build on SGLang 2027.
Personal developer team project, not an official iFLYTEK product.

**Pre-competition v0.2.0 (2026-12-30):** Spark native tool-call protocol, four reviewed
versioned executable skill packages, integrity-locked offline staging and AMD launch/check scripts.
25 tests pass; the packaged mock runs in an isolated Linux network namespace. On 2026-12-30,
all four private SkillHub v0.2.0 packages were published and reinstalled with the pinned official CLI;
registry provenance, reviewed bytes, and the registry-staged offline mock check passed.
**Real Spark-X2.6 inference on AMD ROCm remains unverified.** No claimed model benchmark.

## Quick offline check (no weights, no SGLang, Python 3.10+)

```bash
python3 -m unittest discover -s tests -v
python3 -m skillbox.bundle stage --dest ./offline-bundle
bash scripts/start.sh --mock --bundle ./offline-bundle --check
bash scripts/start.sh --mock --bundle ./offline-bundle
# http://127.0.0.1:8080
```

The mock exercises deterministic real file operations, not model inference. On Linux,
if supported: `unshare -Urn bash scripts/start.sh --mock --bundle ./offline-bundle --check`.
It must produce `passed: true` and `revenue sum = 400`.

## Real Spark-X2.6 on SGLang

Use the competition-provided AMD ROCm image, staged model snapshot, and exact image digest.
Official model cards: [4B](https://huggingface.co/XHToken/Spark-X2.6-4B) / [1.7B](https://huggingface.co/XHToken/Spark-X2.6-1.7B).
Spark uses `spark25` tool parser, `qwen3` reasoning parser, and local `chat_template.jinja`.
The launch validates weights/tokenizer/shards, checks SGLang options, starts on loopback,
and waits for both health and the expected served model. It never falls back to a cloud API or mock.
Native mode sends OpenAI-compatible tools, returns tool-call IDs and results to the model,
and defaults to thinking off for short bounded tasks. `SPARK_THINKING=low|high` and
`SPARK_PROTOCOL=json` are explicit comparison options, not automatic fallbacks.
The official model card's documented SGLang examples do not establish compatibility
with this competition's AMD image. Validate model architecture, parser and template on the actual ROCm image.

See [offline deployment guide](docs/OFFLINE.md) for the exact online staging and offline execution
commands including isolated GPU container check.

## SkillHub

The four folders in `skills/` are complete SkillHub-compatible packages, version 0.2.0:
`SKILL.md` and a reviewed `skillbox.json` execution contract. The runtime implements the
trusted local handlers; it never executes a downloaded script or blindly follows package prose.
Installed packages must match the checked-in reviewed bytes, including tool schemas and argument constraints,
to enter a verified bundle. The official CLI staging command uses an explicit namespace, version and registry;
the offline runtime reads the resulting files and verifies their metadata and hashes.

Publication is separate and requires the namespace owner's permissions. Registry metadata alone
does not prove an actual install; the unit test mocks the CLI boundary and labels that origin as a test fixture.
On 2026-12-30 the private personal-namespace publication was confirmed in the registry UI, and
the [official CLI install verification](https://github.com/FenjuFu/spark-skillbox/actions/runs/52706223475)
passed for all four exact packages. These private packages require authorized online staging; judging uses
the staged local bundle, not the registry, and no credentials are needed at runtime.
See the [guide](docs/OFFLINE.md) and [official CLI](https://github.com/iflytek/skillhub/blob/main/cli/README.md).

## Evaluation

```bash
python3 -m skillbox.cli --backend mock eval --out runs/mock.json
# Real model (from an already running, verified SGLang endpoint):
python3 -m skillbox.cli --backend sglang --model spark2.6 --protocol native \
  --skills-only --skill-dir offline-bundle/skills eval --out runs/4b.json
```

12 synthetic tasks, skills vs no-skill, reported token use, latency and traces.
The no-skill arm cannot see workspace files; it is a capability ablation, not model training uplift.
Use the same prompts, model revision, hardware and decode parameters per comparison.
Missing usage is null. Review string matches before claiming semantic evaluation quality.

## Repository map

- `skillbox/`: native/JSON adapters, skill contracts, local execution, CLI, evaluation, web app, bundle tooling
- `skills/`: four publishable versioned skill packages
- `fixtures/`: synthetic task data
- `scripts/start.sh`: on-host one-click launch
- `scripts/container-check.sh`: digest-pinned, no-pull, network-none ROCm container check
- `tests/`: deterministic, native-protocol and offline bundle tests
- `docs/BASELINE.md`: immutable original and v2 pre-competition baseline records
- `results/precompetition-v2-checks.json`: measured local acceptance evidence
- `results/precompetition-registry-checks.json`: actual registry publication/install verification evidence

See [competition rules](https://datawhalechina.github.io/zero-to-sglang/ch/hackathon/rules.html).
Everything in this version predates the build week; only subsequent eligible additions may be submitted as competition work.
