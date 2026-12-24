import math

from runguard.policies.models import Decision, Policy, PolicyError, Verdict
from runguard.statistics.models import PairedEvidence, TInterval

# Absorbs floating-point error such as 0.80 - 0.81 = -0.010000000000000009, so
# a change exactly at a threshold is not treated as beyond it.
_ABSOLUTE_TOLERANCE = 1e-12

# A PASS is narrow when the gap between the limit and the interval is under this
# share of the distance from the interval's end to the average. In simulation,
# repeating such a comparison with new seeds passes less than half the time; see
# ADR-0005.
_NARROW_PASS = 0.25


def evaluate(evidence: PairedEvidence, policy: Policy) -> Decision:
    """Decide whether the evidence supports accepting the candidate.

    - Fail: the average regression is larger than the policy allows.
    - Pass: enough seeds, and the whole interval is better than that limit.
    - Warn: everything else, because the evidence does not settle it.

    Fail uses the observed average, so a large drop is blocked even with few
    seeds. Pass is never given with fewer than `min_seeds` pairs.
    """
    mean = evidence.mean_improvement
    if not math.isfinite(mean):
        raise PolicyError("The average improvement is not a finite number")

    limit = -policy.max_regression
    count = evidence.sample_size
    improved = f"{evidence.positive_pairs.count}/{count} seeds improved"
    mean_interval = evidence.mean_interval
    interval = mean_interval if isinstance(mean_interval, TInterval) else None

    if _is_below(mean, limit):
        reason = (
            f"average is worse by {-mean:.4g}, more than the allowed "
            f"{policy.max_regression:.4g}; {improved}"
        )
        if count < policy.min_seeds:
            reason += f" (only {count} of the {policy.min_seeds} required seeds)"
        elif interval is not None and _is_below(interval.upper, limit):
            beyond = "below zero" if limit == 0 else "entirely beyond that limit"
            reason += f"; {_describe(interval)} is {beyond}"
        elif interval is not None:
            reason += (
                f" (the {_describe(interval)} still includes acceptable values, "
                "so this may be noise)"
            )
        return Decision(verdict=Verdict.FAIL, reason=reason, policy=policy)

    average = f"average {mean:+.4g}, {improved}"
    if interval is None or count < policy.min_seeds:
        return Decision(
            verdict=Verdict.WARN,
            reason=(
                f"{average}, but {count} {'seed is' if count == 1 else 'seeds are'} "
                f"not enough evidence (policy requires {policy.min_seeds})"
            ),
            policy=policy,
        )

    if _is_below(limit, interval.lower):
        if _is_below(0.0, interval.lower):
            conclusion = f"{_describe(interval)} is above zero"
        else:
            conclusion = (
                f"{_describe(interval)} stays within the allowed regression of "
                f"{policy.max_regression:.4g}, but does not show an improvement"
            )
        if interval.lower - limit < _NARROW_PASS * (mean - interval.lower):
            conclusion += "; this is a narrow pass that may not repeat, so add seeds"
        return Decision(
            verdict=Verdict.PASS, reason=f"{average}; {conclusion}", policy=policy
        )

    problem = (
        "does not rule out zero change"
        if policy.max_regression == 0
        else "does not rule out a regression beyond the allowed "
        f"{policy.max_regression:.4g}"
    )
    return Decision(
        verdict=Verdict.WARN,
        reason=(
            f"{average}, but the {_describe(interval)} {problem}: not enough evidence"
        ),
        policy=policy,
    )


def _is_below(value: float, threshold: float) -> bool:
    return value < threshold and not math.isclose(
        value, threshold, rel_tol=1e-9, abs_tol=_ABSOLUTE_TOLERANCE
    )


def _describe(interval: TInterval) -> str:
    return (
        f"{interval.confidence_level * 100:g}% interval "
        f"[{interval.lower:+.4g}, {interval.upper:+.4g}]"
    )
