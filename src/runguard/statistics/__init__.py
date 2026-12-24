"""Statistical evidence calculations for paired experiment comparisons."""

from runguard.statistics.bootstrap import (
    BootstrapError,
    bootstrap_mean,
    build_bootstrap_config,
)
from runguard.statistics.effect_size import EffectSizeError, paired_cohens_dz
from runguard.statistics.evidence import EvidenceError, build_paired_evidence
from runguard.statistics.models import (
    BootstrapConfig,
    BootstrapInterval,
    BootstrapMethod,
    BootstrapStatistic,
    EffectSize,
    EffectSizeMethod,
    InsufficientEvidence,
    InsufficientEvidenceReason,
    IntervalMethod,
    LeaveOnePairOutChange,
    LeaveOnePairOutEvidence,
    MetricConflictEvidence,
    MultiMetricEvidence,
    PairedEvidence,
    PositivePairEvidence,
    TInterval,
)
from runguard.statistics.multi_metric import (
    MultiMetricError,
    build_multi_metric_evidence,
)
from runguard.statistics.sensitivity import SensitivityError, leave_one_pair_out
from runguard.statistics.t_interval import TIntervalError, paired_t_interval

__all__ = [
    "BootstrapConfig",
    "BootstrapError",
    "BootstrapInterval",
    "BootstrapMethod",
    "BootstrapStatistic",
    "EffectSize",
    "EffectSizeError",
    "EffectSizeMethod",
    "EvidenceError",
    "InsufficientEvidence",
    "InsufficientEvidenceReason",
    "IntervalMethod",
    "LeaveOnePairOutChange",
    "LeaveOnePairOutEvidence",
    "MetricConflictEvidence",
    "MultiMetricError",
    "MultiMetricEvidence",
    "PairedEvidence",
    "PositivePairEvidence",
    "SensitivityError",
    "TInterval",
    "TIntervalError",
    "bootstrap_mean",
    "build_bootstrap_config",
    "build_multi_metric_evidence",
    "build_paired_evidence",
    "leave_one_pair_out",
    "paired_cohens_dz",
    "paired_t_interval",
]
