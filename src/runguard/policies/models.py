from enum import StrEnum

from pydantic import Field

from runguard.domain.models import CanonicalModel

# With fewer pairs, a percentile bootstrap interval excludes "no change" too
# often by chance; see ADR-0005 for the simulated false-pass rates.
DEFAULT_MIN_SEEDS = 10


class PolicyError(ValueError):
    """Raised when a policy is invalid or a comparison violates its guards."""


class Verdict(StrEnum):
    PASS = "pass"
    WARN = "warn"
    FAIL = "fail"


class Policy(CanonicalModel):
    """Thresholds for one decision.

    `max_regression` is an absolute amount in the metric's own units.
    """

    min_seeds: int = Field(default=DEFAULT_MIN_SEEDS, ge=2)
    max_regression: float = Field(default=0.0, ge=0, allow_inf_nan=False)
    allowed_config_differences: list[str] = Field(default_factory=list)


class Decision(CanonicalModel):
    verdict: Verdict
    reason: str = Field(min_length=1)
    policy: Policy
