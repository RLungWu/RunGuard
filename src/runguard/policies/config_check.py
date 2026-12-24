from collections.abc import Collection

from runguard.comparison.models import ConfigComparisonEvidence, ConfigDifference
from runguard.policies.models import PolicyError


def check_config_differences(
    evidence: ConfigComparisonEvidence, allowed: Collection[str]
) -> None:
    """Reject config differences that were not declared as intended."""
    unexpected = [key for key in evidence.differing_keys if key not in allowed]
    if not unexpected:
        return

    details = "; ".join(_describe(evidence, key) for key in unexpected)
    raise PolicyError(
        f"Baseline and candidate configs differ in undeclared keys: {details}. "
        "If a difference is the change being tested, declare it with "
        "--allow-config-diff KEY or allowed_config_differences in the policy"
    )


def _describe(evidence: ConfigComparisonEvidence, key: str) -> str:
    matches = [
        (pair.seed, difference)
        for pair in evidence.pairs
        for difference in pair.differences
        if difference.key == key
    ]
    seed, first = matches[0]
    return (
        f"{key} ({_value(first, 'baseline')} → {_value(first, 'candidate')} at "
        f"seed {seed}, {len(matches)}/{len(evidence.pairs)} pairs)"
    )


def _value(difference: ConfigDifference, side: str) -> str:
    if side == "baseline":
        present, value = difference.baseline_present, difference.baseline_value
    else:
        present, value = difference.candidate_present, difference.candidate_value
    return repr(value) if present else "missing"
