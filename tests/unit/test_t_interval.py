import math

import pytest

from runguard.statistics.models import (
    InsufficientEvidence,
    InsufficientEvidenceReason,
    TInterval,
)
from runguard.statistics.t_interval import (
    TIntervalError,
    paired_t_interval,
    t_critical_value,
)


@pytest.mark.parametrize(
    ("degrees_of_freedom", "expected"),
    # Published two-sided 95% values.
    [(1, 12.706), (2, 4.303), (4, 2.776), (9, 2.262), (19, 2.093), (30, 2.042)],
)
def test_critical_value_matches_published_table(
    degrees_of_freedom: int, expected: float
) -> None:
    assert t_critical_value(0.95, degrees_of_freedom) == pytest.approx(
        expected, abs=5e-4
    )


def test_interval_matches_hand_calculation() -> None:
    # Mean 2, standard deviation 1, three values: 2 ± 4.302653 / sqrt(3).
    interval = paired_t_interval([1.0, 2.0, 3.0])

    assert isinstance(interval, TInterval)
    assert interval.mean == 2
    assert interval.lower == pytest.approx(2 - 4.302653 / math.sqrt(3), abs=1e-6)
    assert interval.upper == pytest.approx(2 + 4.302653 / math.sqrt(3), abs=1e-6)
    assert interval.sample_size == 3
    assert interval.confidence_level == 0.95


def test_identical_values_give_zero_width() -> None:
    interval = paired_t_interval([0.5, 0.5, 0.5])

    assert isinstance(interval, TInterval)
    assert interval.lower == interval.mean == interval.upper == 0.5


@pytest.mark.parametrize("values", [[], [0.1]])
def test_fewer_than_two_values_is_insufficient(values: list[float]) -> None:
    result = paired_t_interval(values)

    assert isinstance(result, InsufficientEvidence)
    assert result.reason is InsufficientEvidenceReason.FEWER_THAN_TWO_PAIRS


@pytest.mark.parametrize("level", [0.0, 1.0, -0.5, math.nan])
def test_invalid_confidence_level_is_rejected(level: float) -> None:
    with pytest.raises(TIntervalError, match="Confidence level"):
        paired_t_interval([0.1, 0.2], confidence_level=level)


@pytest.mark.parametrize("value", [math.nan, math.inf])
def test_non_finite_values_are_rejected(value: float) -> None:
    with pytest.raises(TIntervalError, match="finite"):
        paired_t_interval([0.1, value])
