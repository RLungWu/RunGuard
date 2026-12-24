# ADR-0005: Decide Pass, Warn, or Fail Conservatively

## Status

Accepted, 2026-12-24.

## Context

RunGuard produced statistical evidence but no answer. `v0.1` must turn the
evidence into a verdict that a person or a CI job can act on. Users often have
only three to five seeds, where a percentile bootstrap interval is unreliable.

## Decision

Values are direction-aware improvements: positive means the candidate is
better. `max_regression` is an absolute amount in the metric's units. The rules
are applied in this order:

1. **FAIL** when the average is worse than `-max_regression`.
2. **WARN** when there are fewer than `min_seeds` pairs.
3. **PASS** when the interval's lower bound is above `-max_regression`.
4. **WARN** otherwise.

FAIL exits with status 1, PASS and WARN with 0, and invalid input with 2.

A FAIL uses the observed average rather than the interval. A gate that ignored
a large drop until ten seeds existed would never block anything for users with
five. The cost is that noise can cause a FAIL, so the reason says when the
sample is small or the interval still includes acceptable values. With enough
seeds and an interval entirely beyond the limit, the reason shows the interval.

`min_seeds` defaults to 10. `benchmarks/false_pass_rate.py` simulates
candidates with no real effect and counts how often the interval alone would
PASS (4,000 trials each):

| Seeds | Normal | Heavy-tailed | Right-skewed | Left-skewed |
| --- | --- | --- | --- | --- |
| 3 | 12.2% | 12.3% | 4.9% | 26.8% |
| 5 | 8.2% | 8.7% | 2.8% | 18.1% |
| 10 | 4.2% | 4.8% | 2.1% | 11.7% |
| 20 | 3.3% | 4.5% | 2.1% | 7.5% |

Left-skewed means that most seeds improve slightly and a rare seed collapses.
No rule can see a collapse that is absent from the sample, so this risk remains
at ten seeds and is documented in the README.

Config differences between paired runs are errors unless the user declares the
key. The tested change itself must therefore be declared, which makes
accidental differences visible. Runs without any config are accepted, but the
output states that config was not checked.

Policies are TOML files because Python 3.11 reads TOML without a dependency.

## Alternatives Considered

* **FAIL only when the whole interval is beyond the limit.** Rejected because
  a large but noisy drop would not block CI.
* **Always WARN below `min_seeds`, even for a drop.** Rejected for the same
  reason. The protection against small samples matters most for PASS.
* **Require a minimum share of improved seeds.** Rejected as a third threshold
  that overlaps with the interval. The count is still shown in every reason.
* **YAML policies**, as first planned. Rejected because they need a dependency.

## Consequences

* A PASS with `max_regression = 0` is evidence of an improvement. With a larger
  value it can mean "not worse than allowed", and the reason says so.
* With `max_regression = 0`, a harmless change fails about half the time.
  Users who test for "no regression" should set a tolerance.
* The bootstrap options on the command line can change a verdict, so they are
  always printed with the interval.
