# Pre-competition baseline record

Recorded 2026-12-30 (Beijing time), before the 2027-01-11 start. The baseline is preparatory and must not be presented as work completed during competition.

## Baseline inventory

- Original Python local harness, SGLang HTTP adapter, safe workspace tool dispatcher, mock transport and local browser interface.
- Four bundled sample skill packages and SkillHub installed-directory discovery; no live SkillHub publishing/install yet.
- 12 synthetic tasks, deterministic substring scoring, two arms (skills on/off) and JSON trace output.
- Unit + loopback HTTP protocol tests, no real weights or GPU and no external API.
- Baseline reference: Git commit / branch `pre-competition-baseline`; local annotated tag `pre-competition-20261230`. Never amend baseline; make subsequent commits on a new development branch.

## During competition

1. Confirm team and eligibility; record the opening commit and exact supplied ROCm image digest.
2. Validate Spark-X2.6-1.7B/4B on Radeon PRO W7900D, local checkpoints and one-click startup in actual offline environment; collect genuine model runs.
3. Expand user-facing workflow and held-out tasks, stage authorized registry-installed skills for the disconnected judge, and compare baseline vs contest additions. Record all new files and code changes.
4. Capture model revision, hardware, SGLang version, repeat count, token usage, latency and failures; retain raw logs. No fabricated scores.
5. Deliver evaluation commit, README + launch command and 90-second offline demonstration before 2027-01-15 24:00 CST. Direction 2 is optional and needs its own fixed-model benchmark; this baseline targets direction 1 only.

## Scoring caveat

The smoke fixture confirms plumbing, not real model quality. No-skill tasks depend on workspace data unavailable to the model by design. Exact substring scoring is intentionally simple and may produce false positives; add semantic/structured matchers and artifact validation during competition. Do not claim AMD acceleration or measured inference throughput until tested.

## v0.2.0 update — 2026-12-30 (pre-competition)

The original baseline remains immutable at [f181dd3f2475f703c454d6c36f89733ca16347ca](https://github.com/FenjuFu/spark-skillbox/commit/f181dd3f2475f703c454d6c36f89733ca16347ca)
and branch `pre-competition-baseline`. The v2 snapshot is recorded separately at branch
`pre-competition-baseline-v2`. Both predate official development and are not competition-created work.

New pre-competition content:
- Spark native OpenAI tool-call and result-message loop, configurable thinking effort and explicit legacy JSON mode.
- Four publishable v0.2.0 packages with reviewed declarative tool contracts; safe local handler dispatch,
  versioned official CLI installation command, identity/hash checks and no arbitrary downloaded code.
- Asset staging, immutable-file inventory, staged checkpoint checks, Spark parser/template startup,
  strict bundle-only skill roots, GPU container launch with network none, no automatic downloads.
- 25 deterministic tests; native HTTP protocol double; CLI command boundary fixture; true isolated-network
  **mock** launch. [Local test evidence](../results/precompetition-v2-checks.json).

Limitations: real SGLang/ROCm, real model weights, and actual live SkillHub publication/install have not been run.
No performance or accuracy improvement is claimed. No actual registry metadata was fabricated.
Personal SkillHub namespace confirmed in the registry UI; the concrete namespace ID is not committed to the public repo.
See [offline deployment instructions](OFFLINE.md). At competition start pin the final pre-competition commit,
including any other preparatory work completed before 2027-01-11, and record all eligible new changes separately.

## 2026-12-30: registry publication packaging and connected release workflow

Post-v2 preparatory work: deterministic ZIP builder, official CLI GitHub Actions
preflight, explicitly dispatched private publication/registry-install verification,
with no registry credentials in source. The original v1/v2 snapshots remain fixed.
This connected preparation path is not part of the offline judging runtime.
Registry upload through the web file chooser was not confirmed; CLI submission/review
and genuine GPU execution must be recorded separately when observed.

## 2026-12-30: real SkillHub publication and install verification

Recorded before competition; the original v1, v2 and registry-prep branches remain unchanged.
The registry workflow source was [54078cc4ffa4c28e81c4ed4404d7ad86f63b854e](https://github.com/FenjuFu/spark-skillbox/commit/54078cc4ffa4c28e81c4ed4404d7ad86f63b854e).

- Private CLI submissions succeeded for action-items, csv-summary, document-search and text-stats,
  each version 0.2.0 ([publish run](https://github.com/FenjuFu/spark-skillbox/actions/runs/52704621901)).
- Each subsequently showed published status in the personal registry dashboard; visibility remained private.
- [Verify run](https://github.com/FenjuFu/spark-skillbox/actions/runs/52706223475) used the pinned official
  CLI 0.3.2 to install all four actual registry packages, verify namespace/version/registry metadata and
  byte-level equality to reviewed source, stage a registry-required bundle, verify its integrity, and pass
  the deterministic mock check. This was a connected runner's mock execution, not GPU inference or proof
  of an independently network-isolated registry-installed run.
- The short-lived SkillHub publication token was revoked after verification. No token or personal namespace
  identifier is committed. The GitHub deletion of the revoked-token secret requires additional account
  authentication; its removal is not asserted here.

See [structured evidence](../results/precompetition-registry-checks.json). The remaining major acceptance gate
is real Spark-X2.6 on the organizer's AMD image with the registry-installed bundle, no network, and a recorded
model revision, image digest and real task traces. Keep all preparatory commits in the declared opening baseline.
