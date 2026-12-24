# ADR-0005: Decide Pass, Warn, or Fail Conservatively

## Status

Accepted, 2026-12-24. Since `v0.2.0` the interval is a paired t interval instead
of a percentile bootstrap, and narrow passes are marked.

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

The interval is a two-sided 95% paired t interval for the mean improvement.
`benchmarks/false_pass_rate.py` simulates candidates with no real effect and
counts how often the interval alone would PASS (4,000 trials each; 2.5% is
ideal). The percentile bootstrap used in `v0.1` is shown for comparison:

| Seeds | Interval | Normal | Heavy-tailed | Right-skewed | Left-skewed |
| --- | --- | --- | --- | --- | --- |
| 5 | paired t | 2.8% | 2.1% | 0.5% | 10.3% |
| 5 | percentile | 8.2% | 8.7% | 2.8% | 18.1% |
| 10 | paired t | 1.9% | 1.8% | 0.4% | 9.6% |
| 10 | percentile | 4.2% | 4.8% | 2.1% | 11.7% |
| 20 | paired t | 2.2% | 2.4% | 0.5% | 6.9% |
| 20 | percentile | 3.3% | 4.5% | 2.1% | 7.5% |

Differences from 2,000 real training seeds of the digits example, shifted to
have no effect, agree: 2.0% for paired t and 4.3% for percentile with ten seeds
(`benchmarks/repeat_pass_rate.py`).

`min_seeds` stays at 10. With the t interval the reason is no longer mainly the
false-pass rate: a real improvement of one standard deviation passes 80% of the
time with ten seeds but 41% with five (normal data), and fewer seeds are less
likely to show a rare collapse.

A PASS is called narrow when the gap between the limit and the interval is less
than a quarter of the distance from the interval's end to the average. In the
same benchmark, repeating such a comparison with ten new seeds passed 46% to 49%
of the time, against 61% for the clearest passes. This assumes true effects
spread evenly between zero and one standard deviation. The rate changes
gradually, so the quarter marks where a repeat becomes less likely than not, not
a sharp boundary. The verdict stays PASS.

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
* **Keep the percentile bootstrap.** Rejected because it is too narrow for small
  samples. It is still printed, but does not affect the verdict.
* **BCa bootstrap.** Rejected because it was no better than the percentile
  interval with ten seeds of normal data (4.3%).
* **WARN for a narrow pass.** Rejected because it only moves the limit, and the
  new limit would have narrow cases of its own.
* **Require a minimum share of improved seeds.** Rejected as a third threshold
  that overlaps with the interval. The count is still shown in every reason.
* **YAML policies**, as first planned. Rejected because they need a dependency.

## Consequences

* A PASS with `max_regression = 0` is evidence of an improvement. With a larger
  value it can mean "not worse than allowed", and the reason says so.
* With `max_regression = 0`, a harmless change fails about half the time.
  Users who test for "no regression" should set a tolerance.
* The confidence level can change a verdict, so it is always printed with the
  interval. The bootstrap seed and resample count cannot.
* A PASS is harder to get than in `v0.1`; some earlier PASS results become WARN.
* The t interval assumes roughly normal differences between seeds. A rare
  collapse still causes about 10% wrong passes with ten seeds.
