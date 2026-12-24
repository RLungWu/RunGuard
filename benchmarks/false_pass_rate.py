"""Estimate how often the PASS rule accepts a candidate that changes nothing.

The true mean improvement is zero in every simulated comparison, so each PASS
is a mistake. This is the evidence behind the default `min_seeds` in ADR-0005.
"""

import numpy as np

TRIALS = 4000
RESAMPLES = 1000
SEED_COUNTS = (3, 4, 5, 6, 8, 10, 15, 20)


def false_pass_rate(rng: np.random.Generator, improvements: np.ndarray) -> float:
    """Share of trials whose 95% percentile interval lies above zero."""
    size = improvements.shape[1]
    passes = 0
    for chunk in np.array_split(improvements, 20):
        indices = rng.integers(0, size, size=(len(chunk), RESAMPLES, size))
        means = np.take_along_axis(chunk[:, None, :], indices, axis=2).mean(axis=2)
        passes += int((np.quantile(means, 0.025, axis=1) > 0).sum())
    return passes / len(improvements)


def main() -> None:
    rng = np.random.default_rng(0)
    print("seeds  normal  heavy-tailed  right-skewed  left-skewed")
    for size in SEED_COUNTS:
        shape = (TRIALS, size)
        samples = (
            rng.normal(size=shape),
            rng.standard_t(3, size=shape),
            rng.exponential(size=shape) - 1,
            1 - rng.exponential(size=shape),
        )
        normal, heavy, right, left = (false_pass_rate(rng, x) for x in samples)
        print(f"{size:5}  {normal:6.1%}  {heavy:12.1%}  {right:12.1%}  {left:11.1%}")


if __name__ == "__main__":
    main()
