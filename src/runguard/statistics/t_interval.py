import math
from collections.abc import Sequence
from statistics import stdev

from runguard.statistics.models import (
    InsufficientEvidence,
    InsufficientEvidenceReason,
    TInterval,
)


class TIntervalError(ValueError):
    """Raised when values cannot be used for a t interval."""


def paired_t_interval(
    values: Sequence[float], *, confidence_level: float = 0.95
) -> TInterval | InsufficientEvidence:
    """Two-sided t interval for the mean of paired improvements.

    Identical values give an interval of zero width.
    """
    if not 0 < confidence_level < 1:
        raise TIntervalError("Confidence level must be between 0 and 1")
    if not all(math.isfinite(value) for value in values):
        raise TIntervalError("Paired improvements must be finite")

    sample_size = len(values)
    if sample_size < 2:
        return InsufficientEvidence(
            reason=InsufficientEvidenceReason.FEWER_THAN_TWO_PAIRS,
            detail="A paired t interval requires at least two paired observations",
            sample_size=sample_size,
        )

    # Match the arithmetic mean used by the comparison and bootstrap paths.
    mean = sum(values) / sample_size
    critical_value = t_critical_value(confidence_level, sample_size - 1)
    margin = critical_value * stdev(values) / math.sqrt(sample_size)
    return TInterval(
        mean=mean,
        lower=mean - margin,
        upper=mean + margin,
        confidence_level=confidence_level,
        sample_size=sample_size,
    )


def t_critical_value(confidence_level: float, degrees_of_freedom: int) -> float:
    """Value t for which P(|T| <= t) equals the confidence level.

    The probability has a finite series for whole degrees of freedom
    (Abramowitz and Stegun, 26.7.3 and 26.7.4). It increases with the angle
    atan(t / sqrt(degrees_of_freedom)), so bisection on the angle finds t.
    """
    low, high = 0.0, math.pi / 2
    while True:
        middle = (low + high) / 2
        if middle in (low, high):
            return math.sqrt(degrees_of_freedom) * math.tan(middle)
        if _central_probability(middle, degrees_of_freedom) < confidence_level:
            low = middle
        else:
            high = middle


def _central_probability(angle: float, degrees_of_freedom: int) -> float:
    sine, cosine = math.sin(angle), math.cos(angle)
    odd = degrees_of_freedom % 2 == 1
    if degrees_of_freedom == 1:
        return 2 * angle / math.pi

    term = cosine if odd else 1.0
    total = term
    for power in range(3 if odd else 2, degrees_of_freedom - 1, 2):
        term *= (power - 1) / power * cosine**2
        total += term
    if odd:
        return 2 / math.pi * (angle + sine * total)
    return sine * total
