"""Check the interval methods on real training noise, and how often a PASS repeats.

Trains the digits example on many seeds. Their paired differences, shifted to
have mean zero, act as a realistic "no effect" population. For the repeat check,
the true effect of every simulated change is drawn evenly between zero and one
standard deviation, so the repeat rates depend on that assumption.
"""

import argparse
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from false_pass_rate import METHODS, TRIALS, lower_bounds

sys.path.insert(0, str(Path(__file__).parents[1] / "examples" / "digits"))
from train import train  # noqa: E402

SEEDS_PER_COMPARISON = 10
MARGINS = (0.0, 0.1, 0.25, 0.5, 1.0, np.inf)


def paired_differences(candidate: str, seeds: int) -> np.ndarray:
    # Start beyond the seeds of the committed example runs.
    jobs = [(v, 1000 + s) for v in ("baseline", candidate) for s in range(seeds)]
    with ProcessPoolExecutor(5) as pool:
        runs = list(pool.map(train, jobs, chunksize=20))
    scores = np.array([run["summary_metrics"]["test_accuracy"] for run in runs])
    return scores[seeds:] - scores[:seeds]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=2000)
    args = parser.parse_args()

    rng = np.random.default_rng(0)
    real = paired_differences("wider", args.seeds)
    noise = (real - real.mean()) / real.std()
    print(
        f"digits, wider - baseline over {args.seeds} seeds: mean {real.mean():+.4f}, "
        f"SD {real.std():.4f}, skewness {(noise**3).mean():+.2f}\n"
    )

    print("seeds  effect   " + "  ".join(f"{method:>10}" for method in METHODS))
    for size in (5, 10, 20):
        for label, population in (("none", noise), ("actual", real)):
            bounds = lower_bounds(rng, rng.choice(population, (TRIALS, size)))
            rates = "  ".join(f"{(bounds[m] > 0).mean():10.1%}" for m in METHODS)
            print(f"{size:5}  {label:7}  {rates}")

    trials = TRIALS * 5
    effects = rng.uniform(0, 1, size=(trials, 1))
    first, second = (
        rng.choice(noise, (trials, SEEDS_PER_COMPARISON)) + effects for _ in range(2)
    )
    lower = lower_bounds(rng, first)["percentile"]
    repeated = lower_bounds(rng, second)["percentile"] > 0
    # 0 means the interval touches the limit; 1 means it is one arm away.
    margin = lower / (first.mean(axis=1) - lower)
    print(f"\nPASS with {SEEDS_PER_COMPARISON} seeds: does a repeat also PASS?")
    print("distance to limit  share of PASS  repeat passes")
    for start, end in zip(MARGINS, MARGINS[1:]):
        group = (margin > start) & (margin <= end)
        share = group.sum() / (margin > 0).sum()
        print(
            f"{start:5.2f} to {end:4.2f}  {share:16.1%}  {repeated[group].mean():13.1%}"
        )


if __name__ == "__main__":
    main()
