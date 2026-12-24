"""Estimate how often the PASS rule is wrong, and how often it finds a real gain.

With no effect, the true mean improvement is zero and each PASS is a mistake.
With a real effect, the mean improvement is one standard deviation and each PASS
is correct. The percentile interval is the one RunGuard uses; the paired t and
BCa intervals are alternatives. This is the evidence behind the default
`min_seeds` in ADR-0005 and behind trade-off D13.
"""

import numpy as np
from scipy import stats

TRIALS = 4000
RESAMPLES = 1000
SEED_COUNTS = (3, 4, 5, 6, 8, 10, 15, 20)
METHODS = ("percentile", "t", "BCa")
TAIL = 0.025


def lower_bounds(
    rng: np.random.Generator, improvements: np.ndarray
) -> dict[str, np.ndarray]:
    """Lower end of each two-sided 95% interval, one per row."""
    size = improvements.shape[1]
    bounds: dict[str, list[np.ndarray]] = {method: [] for method in METHODS}
    for chunk in np.array_split(improvements, 20):
        indices = rng.integers(0, size, size=(len(chunk), RESAMPLES, size))
        means = np.take_along_axis(chunk[:, None, :], indices, axis=2).mean(axis=2)
        average = chunk.mean(axis=1)
        bounds["percentile"].append(np.quantile(means, TAIL, axis=1))

        error = chunk.std(axis=1, ddof=1) / np.sqrt(size)
        bounds["t"].append(average - stats.t.ppf(1 - TAIL, size - 1) * error)

        below = (means < average[:, None]).mean(axis=1)
        below += (means == average[:, None]).mean(axis=1) / 2
        edge = 0.5 / RESAMPLES
        bias = stats.norm.ppf(np.clip(below, edge, 1 - edge))
        centred = chunk - average[:, None]
        skew = (centred**3).sum(axis=1) / (6 * (centred**2).sum(axis=1) ** 1.5)
        shifted = bias + stats.norm.ppf(TAIL)
        level = stats.norm.cdf(bias + shifted / (1 - skew * shifted))
        position = np.clip(level * (RESAMPLES - 1), 0, RESAMPLES - 1).astype(int)
        bounds["BCa"].append(np.sort(means, axis=1)[np.arange(len(chunk)), position])
    return {method: np.concatenate(parts) for method, parts in bounds.items()}


def draw_samples(
    rng: np.random.Generator, shape: tuple[int, int]
) -> dict[str, np.ndarray]:
    """Improvements with mean zero."""
    return {
        "normal": rng.normal(size=shape),
        "heavy-tailed": rng.standard_t(3, size=shape),
        "right-skewed": rng.exponential(size=shape) - 1,
        "left-skewed": 1 - rng.exponential(size=shape),
    }


def main() -> None:
    rng = np.random.default_rng(0)
    # The standard deviation of each distribution, so effects are comparable.
    scale = {"heavy-tailed": np.sqrt(3)}
    for title, effect in (("No effect: wrong PASS", 0), ("Real effect: PASS", 1)):
        print(
            f"{title}\nseeds  distribution  " + "  ".join(f"{m:>10}" for m in METHODS)
        )
        for size in SEED_COUNTS:
            for name, sample in draw_samples(rng, (TRIALS, size)).items():
                bounds = lower_bounds(rng, sample + effect * scale.get(name, 1))
                rates = "  ".join(f"{(bounds[m] > 0).mean():10.1%}" for m in METHODS)
                print(f"{size:5}  {name:12}  {rates}")
        print()


if __name__ == "__main__":
    main()
