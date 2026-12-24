# Digits example

Small neural networks trained on the UCI handwritten digits data that ships
with scikit-learn. A seed fixes both the train/test split and the weight
initialisation, and every variant uses the same seeds.

| Variant | Change from baseline | Declare with |
| --- | --- | --- |
| `wider` | 64 hidden units instead of 32 | `--allow-config-diff hidden_units` |
| `more-decay` | weight decay 0.01 instead of 0.0001 | `--allow-config-diff weight_decay` |
| `fewer-epochs` | 10 epochs instead of 30 | `--allow-config-diff epochs` |

`runs.json` holds ten seeds. `runs-5-seeds.json` holds the first five of them.
Both were produced with scikit-learn 1.9.1; other versions or processors may
give slightly different accuracies.

```bash
python examples/digits/train.py --output runs.json
python examples/digits/train.py --seeds 5 --output runs-5-seeds.json
```

## Verdicts

Run from the repository root, changing the candidate and declared key:

```bash
runguard compare --input examples/digits/runs.json \
  --baseline baseline --candidate fewer-epochs --metric test_accuracy \
  --allow-config-diff epochs --policy examples/digits/runguard.toml
```

| Runs | Candidate | First line of the output |
| --- | --- | --- |
| 5 seeds | `wider` | `WARN: average +0.02222, 4/5 seeds improved, but 5 seeds are not enough evidence (policy requires 10)` |
| 10 seeds | `wider` | `PASS: average +0.02519, 9/10 seeds improved; 95% interval [+0.01391, +0.03646] is above zero` |
| 10 seeds | `more-decay` | `FAIL: average is worse by 0.001481, more than the allowed 0; 0/10 seeds improved (the 95% interval [-0.00311, +0.000147] still includes acceptable values, so this may be noise)` |
| 10 seeds | `fewer-epochs` | `FAIL: average is worse by 0.2315, more than the allowed 0; 0/10 seeds improved; 95% interval [-0.2615, -0.2014] is below zero` |

`more-decay` fails by only 0.15 points of accuracy. If a drop that small is
acceptable to you, raise `max_regression` in
[`runguard.toml`](runguard.toml): with `0.005` it becomes a PASS whose reason
states that no improvement was shown.
