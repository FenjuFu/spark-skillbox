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
3. Expand user-facing workflow and held-out tasks, publish/install selected skill packages from a local SkillHub instance, and compare baseline vs contest additions. Record all new files and code changes.
4. Capture model revision, hardware, SGLang version, repeat count, token usage, latency and failures; retain raw logs. No fabricated scores.
5. Deliver evaluation commit, README + launch command and 90-second offline demonstration before 2027-01-15 24:00 CST. Direction 2 is optional and needs its own fixed-model benchmark; this baseline targets direction 1 only.

## Scoring caveat

The smoke fixture confirms plumbing, not real model quality. No-skill tasks depend on workspace data unavailable to the model by design. Exact substring scoring is intentionally simple and may produce false positives; add semantic/structured matchers and artifact validation during competition. Do not claim AMD acceleration or measured inference throughput until tested.
