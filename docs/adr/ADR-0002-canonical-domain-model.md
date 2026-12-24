# ADR-0002: Use a Platform-Independent Canonical Domain Model

## Status

Accepted. Written on 2026-12-24 to record a decision implemented in `v0.0.2`.

## Context

Experiment data can come from hand-written JSON today and from tracking
platforms later. Each source names and nests runs, configs, and metrics
differently. If the comparison code read those formats directly, every new
source would change the statistics and the decision rules, and the same
experiment could get different verdicts depending on where it was stored.

Sources also disagree in ways that matter for a verdict: a value may be
missing, a step may appear twice, or a summary value may differ from the end of
the history.

## Decision

All sources are converted into one set of models in `domain/models.py` before
any analysis: `ExperimentGroup`, `Run`, `RunConfig`, `MetricSeries`,
`MetricPoint`, and `ArtifactReference`. The domain module imports no other
RunGuard module and no tracking SDK.

* **Strict validation.** Models use Pydantic v2 with `strict=True` and
  `extra="forbid"`, so types are not coerced and misspelled fields are errors.
* **Nothing is guessed.** Missing values stay missing. Duplicate steps and
  duplicate run IDs within a group are rejected, not repaired.
* **Summary and history stay separate.** The model does not assume that a
  summary value is the best or final one; ADR-0004 defines how a value is chosen.
* **Incomplete runs can be stored.** A run without a seed or variant is valid
  data, and the comparison decides whether it can be used.
* **Source-specific data has one place.** It goes in `source_metadata`, which
  does not affect a comparison.
* **The caller names the input format.** It is never detected automatically.

## Alternatives Considered

* **Use one platform's format as the internal model.** Rejected because its
  naming and step semantics would leak into the analysis code.
* **Pass plain dictionaries.** Less code, but a typing mistake or a missing key
  would surface late or not at all.
* **Standard-library dataclasses.** No dependency, but validation,
  serialization, and error messages would have to be written by hand.
* **Accept unknown fields.** More convenient, but a misspelled field such as
  `sede` would be ignored without notice.

## Consequences

* A new source only needs an adapter. The three local JSON formats already share
  the same comparison and policy code.
* Tests of the analysis need no network and no tracking platform.
* Pydantic is a runtime dependency, currently the only one.
* Imperfect data is rejected instead of repaired, so users may have to clean
  their exports first.
* The models were designed before any remote source existed. A real platform may
  need fields that are missing today.
* Timestamps and a versioned public schema are not covered.
