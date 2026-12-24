# RunGuard Roadmap

This roadmap records what RunGuard has delivered (M0–M3) and the deliberately small plan from `v0.1` on.

On 2026-12-24 the original M4–M10 plan (structured findings, reports, system metrics, MLflow, production hardening) was replaced by the plan below, because it would have delayed the one thing the tool is for: a usable verdict. The old plan remains in the Git history.

The roadmap is organized around verifiable product capabilities rather than calendar months. Each milestone must produce a working, demonstrable increment and satisfy explicit release criteria before the next milestone begins.

## Product Goal

RunGuard should enable an ML engineer to compare a candidate experiment against a trusted baseline and receive a reproducible, evidence-backed release decision.

The first stable workflow is:

```text
Load experiment runs
→ Normalize run data
→ Validate comparability
→ Pair baseline and candidate seeds
→ Calculate statistical evidence
→ Generate structured findings
→ Apply release policies
→ Return Pass / Warn / Fail
```

## Development Principles

### Vertical slices first

Each milestone should produce an end-to-end usable capability. Infrastructure should not be built without a concrete workflow that validates it.

### Correctness before feature count

A small number of well-defined findings with strong tests is more valuable than many heuristic detectors with unclear behavior.

### Explicit scope

Every milestone must define its non-goals. Features outside the current milestone should be recorded without being added to the active implementation scope.

### Traceable development

Each significant change should connect:

```text
Milestone
→ Issue
→ Pull request
→ Commits
→ Tests
→ Release notes
```

### Stable main branch

All changes should be developed through short-lived branches and merged through pull requests. The main branch should remain installable and pass all required checks.

---

# M0 — Project Foundation

## User Value

Developers can install the package, run the command-line interface, execute the test suite, and understand the project structure.

## Scope

* Python package structure using `src/`.
* `pyproject.toml`.
* CLI scaffolding.
* Unit test setup.
* Ruff configuration.
* Static type checking.
* Pre-commit hooks.
* GitHub Actions.
* Issue templates.
* Pull request template.
* Conventional Commit guidelines.
* Initial architecture document.
* Initial contribution guide.
* Initial release workflow.

## Non-Goals

* W&B integration.
* MLflow integration.
* Statistical comparison.
* Policy evaluation.
* Web interface.
* Language model integration.

## Success Criteria

The following commands must pass in a clean environment:

```bash
pip install -e ".[dev]"
runguard --help
pytest
ruff check .
mypy src
```

The repository must include:

* a documented project structure;
* automated CI checks;
* at least one example unit test;
* a pull request template;
* an issue template;
* the first Architecture Decision Record.

## Planned ADRs

* ADR-0001: Use a modular monolith.
* ADR-0002: Use a platform-independent canonical domain model.
* ADR-0003: not written; it depended on language-model explanations, which are not planned.

## Release

`v0.0.1`

---

# M1 — Canonical Experiment Model

## User Value

Experiment data from different sources can be represented consistently and validated before analysis.

## Scope

Define the core domain model:

* `RunId`
* `RunConfig`
* `MetricPoint`
* `MetricSeries`
* `ArtifactReference`
* `Run`
* `ExperimentGroup`

Implement:

* schema validation;
* serialization and deserialization;
* stable metric ordering;
* missing-value handling;
* duplicate-step validation;
* local JSON adapter;
* representative experiment fixtures.

## Non-Goals

* Statistical interpretation.
* Remote API ingestion.
* Run comparison.
* Release policies.
* Automatic schema migration.

## Success Criteria

* At least three different local experiment formats can be converted into the same canonical representation.
* Invalid metrics fail with explicit errors.
* Serialization round-trip tests pass.
* Domain objects do not import W&B or MLflow SDKs.
* Missing required fields are never silently inferred.
* Fixture data covers both valid and invalid inputs.

## Key Risks

* Different tracking systems may use inconsistent metric step semantics.
* Summary metrics may conflict with the final recorded history value.
* Future adapters may require backend-specific metadata.

## Release

`v0.0.2`

---

# M2 — Local Paired Comparison

## User Value

Users can compare a baseline and candidate across paired seeds using local experiment data.

## Scope

* Baseline and candidate selection.
* Pairing by seed.
* Missing-pair detection.
* Mean paired difference.
* Median paired difference.
* Positive-pair rate.
* Configurable metric direction.
* Structured comparison result.
* CLI output.
* Synthetic comparison scenarios.

## Non-Goals

* Confidence intervals.
* Outlier influence analysis.
* W&B ingestion.
* Release policies.
* Causal interpretation.

## Example

```bash
runguard compare \
  --input tests/fixtures/stable_improvement \
  --baseline baseline \
  --candidate candidate \
  --metric val_f1 \
  --pair-by seed
```

## Success Criteria

* Stable improvement scenarios produce the expected result.
* Single-seed improvement scenarios are not labeled as stable.
* Missing pairs produce explicit warnings or errors.
* Metric direction can be configured as higher-is-better or lower-is-better.
* All comparison results identify their source runs.
* Results are deterministic.

## Release

`v0.0.3`

---

# M3 — Statistical Evidence Engine

## User Value

Users can determine whether an observed improvement is stable, uncertain, or dominated by a small number of runs.

## Scope

* Paired bootstrap confidence intervals.
* Effect size.
* Positive-seed rate.
* Outlier influence analysis.
* Leave-one-pair-out sensitivity.
* Mean and median comparison.
* Metric conflict detection.
* Best-checkpoint and final-checkpoint policies.
* Structured evidence objects.
* Reference statistical implementation.

## Non-Goals

* Automatic causal diagnosis.
* Hyperparameter recommendation.
* Data quality diagnosis.
* Language model explanations.
* Experiment scheduling.

## Benchmark Scenarios

* Stable small improvement.
* Stable regression.
* Improvement dominated by one seed.
* Increased variance with unchanged mean.
* Missing paired runs.
* Final checkpoint regression.
* Best checkpoint improvement.
* Primary metric improvement with secondary metric regression.
* Incompatible baseline and candidate configurations.
* Confounded code and configuration changes.

## Success Criteria

* Statistical outputs match a reference implementation within a defined tolerance.
* Every benchmark scenario produces the expected finding.
* Missing runs are included in the report.
* Sensitivity results identify findings dominated by a single pair.
* Findings distinguish evidence from interpretation.
* All calculations are reproducible from stored inputs.

## Release

`v0.0.4`

---

# v0.1 — Decision

## User Value

One command tells the user whether a change can be trusted.

## Scope

* Pass, Warn, and Fail with a one-sentence reason; FAIL returns a non-zero exit code.
* A small TOML policy: minimum seeds, allowed regression, and allowed config differences.
* Errors for unpaired seeds, missing data, and undeclared config differences.
* A reproducible multi-seed example on a public dataset.
* A README that describes only what works.

See the [v0.1 specification](docs/milestones/v0.1-decision.md) and [ADR-0005](docs/adr/ADR-0005-decision-policy.md).

## Release

`v0.1.0`

---

# v0.2 — More Reliable Verdict

* Decide with a paired t interval, which gives fewer wrong passes with few seeds.
* Mark a PASS that is close to the limit as narrow.

See [ADR-0005](docs/adr/ADR-0005-decision-policy.md).

## Release

`v0.2.0`

---

# Stop or Continue

Use RunGuard on the next real paper experiment. Add new features only if it stops a wrong conclusion or replaces manual comparison. Otherwise the project stays as it is: a small, complete tool.

---

# Later — W&B Input (conditional, not scheduled)

Read runs from Weights & Biases into the canonical model, so results do not have to be exported to JSON by hand. The verdict for equivalent local and W&B input must be identical.

---

# Not Planned

* MLflow or other tracking backends.
* HTML reports or dashboards.
* Language-model explanations.
* Automatic root-cause analysis.
