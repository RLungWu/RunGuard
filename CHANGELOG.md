# Changelog

## [Unreleased]

## [0.2.0] - 2026-12-24

### Changed

- The verdict uses a 95% paired t interval instead of a percentile bootstrap.
  Wrong passes with ten seeds of normal data drop from about 4% to 2%, and some
  earlier PASS results become WARN. See ADR-0005.
- `--random-seed` and `--resamples` no longer affect the verdict. The bootstrap
  interval is still printed for reference.
- `--confidence-level` applies to both intervals.

### Added

- A PASS close to the limit says that it is narrow and may not repeat.
- `mean_interval` in the evidence and the experimental JSON output.

## [0.1.1] - 2026-12-24

Verdicts are unchanged from 0.1.0.

### Added

- A Mario DQN case study with paired seeds in `examples/mario`, including the
  results of a short run, figures, and a draft article in Chinese.
- The false-pass simulation also reports paired t and BCa intervals and the
  chance of finding a real effect. `benchmarks/repeat_pass_rate.py` checks the
  intervals on real training noise and how often a PASS repeats.
- ADR-0002, which records the canonical domain model.

### Changed

- The reason of a FAIL can be longer; scripts should use the exit code or the
  `verdict` in the JSON output instead of matching the text.

### Removed

- The unused M0 module `runguard.comparison.minimal` and the root `main.py`.

### Fixed

- NaN or infinite summary and final-checkpoint values are reported with the
  affected run IDs.
- A FAIL with enough seeds shows the interval when all of it is beyond the
  allowed regression.

## [0.1.0] - 2026-12-24

### Added

- `runguard compare` starts with a PASS, WARN, or FAIL verdict and a
  one-sentence reason. FAIL exits with status 1; invalid input exits with 2.
- TOML policy files (`--policy`) with `min_seeds`, `max_regression`, and
  `allowed_config_differences`. Fewer than `min_seeds` pairs (default 10) can
  never PASS.
- `--allow-config-diff KEY` to declare the config change being tested.
- A ten-seed example on the public UCI digits data in `examples/digits`.
- A simulation of the false-pass rate behind the default `min_seeds`.

### Changed

- Config differences between paired runs are now errors unless declared.
- `--pair-by` is optional and defaults to `seed`.
- The experimental JSON output has separate `decision` and `config_check`
  objects, including every allowed config key that was applied.
- `PairConfigDifferences` records whether the pair has any config at all.
- The roadmap after M3 is reduced to `v0.1` and a conditional `v0.2`.

### Fixed

- A missing input file is reported as invalid input (status 2) instead of a
  traceback with status 1.

### Known Limitations

- One metric per command, local JSON only, and pairing by seed only.
- The percentile interval is too narrow for small samples, most of all when a
  rare seed collapses; see ADR-0005 for simulated rates.

## [0.0.4] - 2026-10-30

This version was prepared but never tagged; its changes ship with 0.1.0.

### Added

- Paired percentile bootstrap confidence interval for the mean direction-aware
  improvement: 95% and 10,000 resamples by default, an explicit recorded
  random seed, the configured confidence level, and seed-ordered resampling.
- Paired Cohen's `d_z` effect size using the `n - 1` sample standard deviation.
- Structured `PairedEvidence` objects with seed-ordered pairs, positive-pair
  evidence, effect size, bootstrap interval, statistic and method parameters,
  and limitations.
- Explicit insufficient-evidence records for fewer than two pairs and for
  zero-variance effect sizes.
- Leave-one-pair-out sensitivity evidence with per-pair source runs, signed
  and absolute mean changes, and the largest-influence seed.
- Signed mean-minus-median improvement in `PairedEvidence`.
- Explicit value selection for comparisons: summary by default, or metric
  history with a `final` or `best` checkpoint policy. Results record the value
  source and policy, and each pair records the selected steps.
- Missing history evidence is reported by reason with the affected run IDs.
- Evidence limitations describe the value source, including that
  best-checkpoint selection can be optimistic.
- Multi-metric evidence combining a primary metric with secondary metrics on
  the same paired runs, with sign-based direction-conflict flags and
  opposing-pair counts, and no severity or release conclusion.
- Descriptive configuration-difference evidence for compared pairs, with no
  compatibility or causal judgment.
- Ten-seed benchmark fixtures and scenario tests for the M3 evidence
  contract, checked against exact and SciPy reference calculations.
- `runguard compare` options `--value-source`, `--checkpoint`,
  `--random-seed`, `--confidence-level`, `--resamples`, and an experimental
  `--format json`.
- Import-boundary tests for the `domain`, `comparison`, and `statistics`
  modules.

### Changed

- `runguard compare` prints statistical evidence after the existing
  comparison summary lines.
- `ComparisonResult.value_source` is now a `ValueSource` enum, and results
  carry `checkpoint_policy`; `ComparisonPair` carries `baseline_step` and
  `candidate_step`. Summary comparisons keep their previous values.
- Bootstrap resample indices are derived from `random()` only, which Python
  keeps stable across versions for a given seed, instead of `random.choices`.
- The package version in `pyproject.toml` now follows the changelog instead of
  declaring `0.1.0`.
- NumPy and SciPy are development-only dependencies used as test references;
  the runtime still depends only on Pydantic.

### Known Limitations

- Only strict pairing is supported; missing seeds or values fail the
  comparison instead of producing partial evidence.
- Percentile bootstrap intervals can be discrete or unstable with about ten
  pairs; median intervals and BCa are not implemented.
- Influence, metric-conflict, and configuration evidence is descriptive; no
  thresholds, outlier labels, compatibility verdicts, or causal claims are
  produced.
- Multi-metric and configuration-difference evidence are available through
  the Python API only.
- The JSON output layout is experimental and not versioned.
- Remote tracking-system adapters, findings, and release policies remain
  future work.

## [0.0.3] - 2026-09-03

### Added

- Canonical local paired comparison by seed for baseline and candidate runs.
- Structured comparison results with mean, median, positive-pair rate, and
  source run provenance.
- Higher-is-better and lower-is-better metric direction support.
- Human-readable CLI output for valid comparisons and explicit invalid-input
  errors.
- Synthetic multi-seed scenarios covering stable, mixed, single-pair,
  lower-is-better, and invalid-pairing cases.

### Known Limitations

- Summary values are source-reported; best- and final-checkpoint selection are
  not implemented.
- Confidence intervals, outlier analysis, incomplete-pair policies, and
  remote tracking-system ingestion remain future work.

## [0.0.2] - 2026-08-26

### Added

- Pydantic-based canonical experiment models.
- Metric point and series validation with deterministic step ordering.
- Canonical run, experiment group, and artifact reference models.
- Local JSON adapters for M0 flat, nested history, and canonical formats.
- Valid and invalid canonical-model fixtures and round-trip tests.

### Known Limitations

- Timestamps and public schema versioning are deferred.
- Remote tracking-system adapters are not included.
- Statistical comparison and release policies remain outside M1.

## [0.0.1] - 2026-08-11

### Added

- Installable `runguard` Python package and CLI entry point.
- Local JSON experiment fixture support for M0.
- Seed-paired baseline and candidate comparison.
- Deterministic mean paired metric difference output.
- pytest, Ruff, mypy, pre-commit hooks, and GitHub Actions CI.
- Unit and end-to-end CLI tests.

### Known Limitations

- Only local JSON fixtures are supported.
- Only scalar metrics and `--pair-by seed` are supported.
- Input validation is intentionally limited and temporary.
- No confidence intervals, outlier analysis, policies, W&B, or MLflow support.
