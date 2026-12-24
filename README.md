# RunGuard

One command that tells you whether a machine learning change can be trusted.

```console
$ runguard compare --input examples/digits/runs-5-seeds.json \
    --baseline baseline --candidate wider --metric test_accuracy \
    --allow-config-diff hidden_units
WARN: average +0.02222, 4/5 seeds improved, but 5 seeds are not enough evidence (policy requires 10)
```

The same change with ten seeds:

```console
$ runguard compare --input examples/digits/runs.json \
    --baseline baseline --candidate wider --metric test_accuracy \
    --allow-config-diff hidden_units
PASS: average +0.02519, 9/10 seeds improved; 95% interval [+0.01391, +0.03646] is above zero
```

These are real training runs on a public dataset, and you can
[reproduce them](#reproduce-the-example). Only the first line of the output is
shown here; the evidence behind the verdict follows it.

RunGuard reads baseline and candidate runs from a JSON file, pairs them by
random seed, and prints Pass, Warn, or Fail with a one-sentence reason. It is
deliberately conservative: when the data cannot settle the question, it says so
instead of passing.

## Install

RunGuard needs Python 3.11 or later and is not on PyPI yet.

```bash
git clone https://github.com/RLungWu/RunGuard.git
cd RunGuard
python3.11 -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Verdicts

| Verdict | Meaning | Exit code |
| --- | --- | --- |
| **PASS** | Enough seeds, and the whole confidence interval is better than the allowed regression | 0 |
| **WARN** | The evidence does not settle it: too few seeds, or the interval is too wide | 0 |
| **FAIL** | The average drop is larger than you allow | 1 |
| error | The comparison itself is invalid | 2 |

FAIL looks at the observed average, so a large drop is blocked even with few
seeds. If the drop may be noise, the reason says so.

A PASS whose interval ends close to the limit is called a narrow pass. In our
simulation, repeating such a comparison with new seeds passes less than half the
time, so add seeds before relying on it.

With the default `max_regression = 0`, a PASS is evidence of an improvement.
With a larger value, a PASS can also mean "not worse than I allow", and the
reason then says that no improvement was shown.

These situations are errors, never silently skipped:

* the two sides have different seeds, or a seed appears twice;
* a run has no seed, or its metric value is missing;
* the configs of a pair differ in a key you did not declare.

Declare the change you are testing with `--allow-config-diff KEY` (repeatable).
If the runs record no config at all, the output says that it was not checked.

## Thresholds

Pass a small TOML file with `--policy runguard.toml`. Every key is optional;
unknown keys are errors.

```toml
min_seeds = 10                      # fewer paired seeds can never PASS
max_regression = 0.0                # allowed average drop, in the metric's units
allowed_config_differences = []     # config keys that may always differ
```

The values above are the defaults. In a
[simulation](benchmarks/false_pass_rate.py) with ten seeds, a change with no
real effect passes about 2% of the time, or about 10% if training sometimes
collapses on a rare seed. A real improvement of one standard deviation passes
about 80% of the time with ten seeds, but only 41% with five. You can lower
`min_seeds`, but you will miss more real improvements.

## Input

One JSON file holds all runs. Each run needs an ID, a variant name, a seed, its
config, and its final metric values:

```json
{
  "group_id": "my-experiment",
  "runs": [
    {
      "run_id": "baseline-seed-0",
      "variant": "baseline",
      "seed": 0,
      "config": {"values": {"lr": 0.001}},
      "metrics": [],
      "summary_metrics": {"val_f1": 0.81}
    }
  ]
}
```

`metrics` can hold per-step history instead; see
[the test fixture](tests/fixtures/canonical-experiment.json) for its layout.

## Options

* `--direction lower-is-better` for metrics such as loss or latency. The
  default is higher-is-better, so set this for those metrics.
* `--value-source history --checkpoint {final,best}` compares a checkpoint from
  metric history instead of the summary value.
* `--confidence-level` sets the level of the interval used for the verdict.
* `--random-seed` and `--resamples` set an extra bootstrap interval that is
  printed for reference. They never change the verdict.
* `--format json` prints the decision, config check, and evidence for scripts. The layout is
  experimental and may change.

## Use in CI

FAIL and invalid input both return a non-zero exit code, so a plain step is
enough to block a merge:

```yaml
- run: >
    runguard compare --input runs.json --baseline baseline --candidate candidate
    --metric val_f1 --policy runguard.toml
```

WARN does not block.

## Reproduce the example

[`examples/digits`](examples/digits) trains small neural networks on the UCI
handwritten digits data that ships with scikit-learn, so nothing is downloaded.
Training all 40 runs takes a few seconds on a laptop.

```bash
pip install -e ".[examples]"
python examples/digits/train.py --output runs.json
runguard compare --input runs.json --baseline baseline --candidate wider \
  --metric test_accuracy --allow-config-diff hidden_units \
  --policy examples/digits/runguard.toml
```

See [its README](examples/digits/README.md) for the other variants, including
one that fails.

## Limits

* It compares one metric at a time and only pairs runs by seed.
* It checks the config you record. It cannot see dataset or code changes that
  are not in the config.
* The interval is a paired t interval. It assumes that the differences between
  seeds are roughly normal and is too optimistic when a rare seed collapses.
* It reads local JSON only.

## Development

```bash
pip install -e ".[dev]"
pytest
ruff check .
mypy src
```

See [CONTRIBUTING.md](CONTRIBUTING.md), [ROADMAP.md](ROADMAP.md), and the
[decision rule ADR](docs/adr/ADR-0005-decision-policy.md).

## License

[MIT](LICENSE)
