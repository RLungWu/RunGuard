from enum import StrEnum

from pydantic import Field

from runguard.comparison.models import (
    CheckpointPolicy,
    ComparisonPair,
    MetricDirection,
    ValueSource,
)
from runguard.domain.models import CanonicalModel


class BootstrapMethod(StrEnum):
    PERCENTILE = "percentile"


class BootstrapStatistic(StrEnum):
    MEAN = "mean"


class BootstrapConfig(CanonicalModel):
    """Parameters that fully describe one bootstrap calculation."""

    confidence_level: float = Field(gt=0, lt=1)
    resamples: int = Field(gt=0)
    random_seed: int
    method: BootstrapMethod = BootstrapMethod.PERCENTILE
    statistic: BootstrapStatistic = BootstrapStatistic.MEAN


class BootstrapInterval(CanonicalModel):
    """Bootstrap output plus the parameters needed to reproduce it."""

    statistic: float
    lower: float
    upper: float
    sample_size: int = Field(gt=0)
    config: BootstrapConfig


class IntervalMethod(StrEnum):
    PAIRED_T = "paired-t"


class TInterval(CanonicalModel):
    """Paired t interval for the mean improvement."""

    method: IntervalMethod = IntervalMethod.PAIRED_T
    mean: float
    lower: float
    upper: float
    confidence_level: float = Field(gt=0, lt=1)
    sample_size: int = Field(ge=2)


class EffectSizeMethod(StrEnum):
    PAIRED_COHENS_DZ = "paired-cohens-dz"


class EffectSize(CanonicalModel):
    """Paired Cohen's d_z with the components needed to recompute it."""

    method: EffectSizeMethod = EffectSizeMethod.PAIRED_COHENS_DZ
    value: float
    mean: float
    standard_deviation: float = Field(gt=0)
    sample_size: int = Field(ge=2)


class InsufficientEvidenceReason(StrEnum):
    FEWER_THAN_TWO_PAIRS = "fewer-than-two-pairs"
    ZERO_VARIANCE = "zero-variance"


class InsufficientEvidence(CanonicalModel):
    """Explicit record that a statistic was not calculated, and why."""

    reason: InsufficientEvidenceReason
    detail: str = Field(min_length=1)
    sample_size: int = Field(ge=0)


class PositivePairEvidence(CanonicalModel):
    """Pairs with strictly positive direction-aware improvement."""

    count: int = Field(ge=0)
    sample_size: int = Field(gt=0)
    rate: float = Field(ge=0, le=1)


class LeaveOnePairOutChange(CanonicalModel):
    """Mean improvement after removing one pair, with its source runs."""

    seed: int
    baseline_run_id: str = Field(min_length=1)
    candidate_run_id: str = Field(min_length=1)
    removed_improvement: float
    leave_one_out_mean: float
    signed_change: float
    absolute_change: float = Field(ge=0)


class LeaveOnePairOutEvidence(CanonicalModel):
    """Influence of each pair on the mean improvement.

    `signed_change` is `leave_one_out_mean - full_mean`. The largest influence
    is a descriptive measurement, not an outlier or dominance label.
    """

    full_mean: float
    sample_size: int = Field(ge=2)
    changes: list[LeaveOnePairOutChange] = Field(min_length=2)
    largest_influence_seed: int


class PairedEvidence(CanonicalModel):
    """Statistical evidence for one paired metric comparison.

    The evidence describes observations and calculation parameters only. It
    does not contain severity, interpretation, or release conclusions.
    """

    group_id: str = Field(min_length=1)
    baseline_variant: str = Field(min_length=1)
    candidate_variant: str = Field(min_length=1)
    metric: str = Field(min_length=1)
    direction: MetricDirection
    value_source: ValueSource
    checkpoint_policy: CheckpointPolicy | None
    pairs: list[ComparisonPair] = Field(min_length=1)
    sample_size: int = Field(gt=0)
    mean_improvement: float
    median_improvement: float
    mean_minus_median_improvement: float
    positive_pairs: PositivePairEvidence
    effect_size: EffectSize | InsufficientEvidence
    mean_interval: TInterval | InsufficientEvidence
    bootstrap: BootstrapInterval | InsufficientEvidence
    leave_one_pair_out: LeaveOnePairOutEvidence | InsufficientEvidence
    limitations: list[str]


class MetricConflictEvidence(CanonicalModel):
    """Direction comparison between the primary and one secondary metric.

    `direction_conflict` is true only when the two mean improvements have
    strictly opposite signs. No threshold or uncertainty is applied; zero is
    not a direction. `opposing_pair_count` counts pairs whose improvements
    have strictly opposite signs.
    """

    primary_metric: str = Field(min_length=1)
    secondary_metric: str = Field(min_length=1)
    primary_mean_improvement: float
    secondary_mean_improvement: float
    direction_conflict: bool
    opposing_pair_count: int = Field(ge=0)
    sample_size: int = Field(gt=0)


class MultiMetricEvidence(CanonicalModel):
    """Evidence for a primary metric and secondary metrics on the same pairs.

    Each metric keeps its full `PairedEvidence`. Conflicts are descriptive and
    contain no severity or release conclusion.
    """

    group_id: str = Field(min_length=1)
    baseline_variant: str = Field(min_length=1)
    candidate_variant: str = Field(min_length=1)
    primary: PairedEvidence
    secondaries: list[PairedEvidence] = Field(min_length=1)
    conflicts: list[MetricConflictEvidence] = Field(min_length=1)
    limitations: list[str]
