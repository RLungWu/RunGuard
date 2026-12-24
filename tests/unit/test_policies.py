from pathlib import Path

import pytest

from runguard.comparison.models import (
    ConfigComparisonEvidence,
    ConfigDifference,
    PairConfigDifferences,
)
from runguard.comparison.paired import compare_group
from runguard.domain.models import ExperimentGroup, Run, RunConfig
from runguard.policies import (
    Decision,
    Policy,
    PolicyError,
    Verdict,
    check_config_differences,
    evaluate,
    load_policy,
)
from runguard.statistics.evidence import build_paired_evidence

STABLE = [0.012, 0.009, 0.011, 0.010, 0.008, 0.014, 0.010, 0.009, 0.011, 0.007]


def _decide(
    improvements: list[float], direction: str = "higher-is-better", **policy: object
) -> Decision:
    sign = 1 if direction == "higher-is-better" else -1
    runs = [
        Run(
            run_id=f"{variant}-{seed}",
            variant=variant,
            seed=seed,
            config=RunConfig(values={}),
            metrics=[],
            summary_metrics={"m": value},
        )
        for seed, improvement in enumerate(improvements)
        for variant, value in (("a", 0.0), ("b", sign * improvement))
    ]
    comparison = compare_group(
        ExperimentGroup(group_id="g", runs=runs), "a", "b", "m", direction=direction
    )
    evidence = build_paired_evidence(comparison, random_seed=0)
    return evaluate(evidence, Policy.model_validate(policy))


def test_consistent_improvement_with_enough_seeds_passes() -> None:
    decision = _decide(STABLE)

    assert decision.verdict is Verdict.PASS
    assert decision.reason.startswith("average +0.0101, 10/10 seeds improved; ")
    assert decision.reason.endswith("is above zero")


def test_lower_is_better_uses_direction_aware_improvement() -> None:
    assert _decide(STABLE, "lower-is-better").verdict is Verdict.PASS
    worse = [-value for value in STABLE]
    assert _decide(worse, "lower-is-better").verdict is Verdict.FAIL


@pytest.mark.parametrize("count", [1, 2, 3, 5, 9])
def test_too_few_seeds_never_pass_even_when_all_improve(count: int) -> None:
    decision = _decide(STABLE[:count])

    assert decision.verdict is Verdict.WARN
    assert "not enough evidence (policy requires 10)" in decision.reason


def test_minimum_seeds_can_be_lowered_explicitly() -> None:
    assert _decide(STABLE[:5], min_seeds=5).verdict is Verdict.PASS
    assert _decide(STABLE[:4], min_seeds=5).verdict is Verdict.WARN


def test_mixed_seeds_warn() -> None:
    decision = _decide([0.06, -0.02, 0.05, -0.01, 0.01], min_seeds=5)

    assert decision.verdict is Verdict.WARN
    assert "average +0.018, 3/5 seeds improved" in decision.reason
    assert "does not rule out zero change" in decision.reason


def test_improvement_from_a_single_seed_warns() -> None:
    values = [0.001, -0.001, 0, 0.002, -0.002, 0.001, -0.001, 0, 0.001, 0.04]

    assert _decide(values).verdict is Verdict.WARN


def test_identical_runs_warn_without_tolerance_and_pass_with_it() -> None:
    assert _decide([0.0] * 10).verdict is Verdict.WARN

    decision = _decide([0.0] * 10, max_regression=0.01)
    assert decision.verdict is Verdict.PASS
    assert decision.reason.endswith("but does not show an improvement")


def test_regression_beyond_allowance_fails() -> None:
    decision = _decide([-value for value in STABLE], max_regression=0.005)

    assert decision.verdict is Verdict.FAIL
    assert "worse by 0.0101, more than the allowed 0.005" in decision.reason
    assert decision.reason.endswith("is entirely beyond that limit")


def test_clear_failure_shows_the_interval() -> None:
    decision = _decide([-value for value in STABLE])

    assert decision.verdict is Verdict.FAIL
    assert "95% interval [-0.0" in decision.reason
    assert decision.reason.endswith("is below zero")
    assert "may be noise" not in decision.reason


def test_regression_within_allowance_does_not_fail() -> None:
    worse = [-value for value in STABLE]

    assert _decide(worse, max_regression=0.02).verdict is Verdict.PASS
    # The average is acceptable, but the interval reaches past the limit.
    assert _decide(worse, max_regression=0.0105).verdict is Verdict.WARN


def test_regression_exactly_at_allowance_does_not_fail() -> None:
    # 0.1 + 0.2 style rounding must not turn "equal" into "more than".
    decision = _decide([0.80 - 0.81] * 10, max_regression=0.01)

    assert decision.verdict is Verdict.WARN


def test_large_drop_fails_even_with_few_seeds() -> None:
    decision = _decide([-0.3, -0.2, -0.25])

    assert decision.verdict is Verdict.FAIL
    assert "only 3 of the 10 required seeds" in decision.reason
    # Even a consistent drop is not presented as settled with too few seeds.
    assert "interval" not in decision.reason


def test_noisy_failure_says_it_may_be_noise() -> None:
    decision = _decide([0.03, -0.031] * 5)

    assert decision.verdict is Verdict.FAIL
    assert "may be noise" in decision.reason
    assert "is below zero" not in decision.reason


def test_narrow_pass_is_marked() -> None:
    # Same spread, so only the distance from zero changes.
    spread = [-0.004, 0.004] * 5
    narrow = _decide([0.0032 + value for value in spread])
    clear = _decide([0.0062 + value for value in spread])

    assert narrow.verdict is clear.verdict is Verdict.PASS
    assert "narrow pass that may not repeat" in narrow.reason
    assert "narrow" not in clear.reason


def test_narrow_pass_is_measured_from_the_allowed_regression() -> None:
    values = [0.0032 + value for value in [-0.004, 0.004] * 5]

    assert "narrow" not in _decide(values, max_regression=0.01).reason
    shifted = [value - 0.01 for value in values]
    assert "narrow" in _decide(shifted, max_regression=0.01).reason


def test_bootstrap_settings_do_not_change_the_decision() -> None:
    runs = [
        Run(
            run_id=f"{variant}-{seed}",
            variant=variant,
            seed=seed,
            config=RunConfig(values={}),
            metrics=[],
            summary_metrics={"m": value},
        )
        for seed, improvement in enumerate(STABLE)
        for variant, value in (("a", 0.0), ("b", improvement))
    ]
    comparison = compare_group(ExperimentGroup(group_id="g", runs=runs), "a", "b", "m")

    decisions = [
        evaluate(
            build_paired_evidence(comparison, random_seed=seed, resamples=resamples),
            Policy(),
        )
        for seed, resamples in ((0, 10), (1, 10), (2, 500))
    ]

    assert decisions[0] == decisions[1] == decisions[2]


def test_non_finite_average_is_rejected() -> None:
    with pytest.raises(ValueError, match="finite"):
        _decide([float("nan")])


def test_load_policy_uses_defaults_for_omitted_keys(tmp_path: Path) -> None:
    path = tmp_path / "policy.toml"
    path.write_text('max_regression = 0\nallowed_config_differences = ["lr"]\n')

    assert load_policy(path) == Policy(
        min_seeds=10, max_regression=0.0, allowed_config_differences=["lr"]
    )


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("min_seed = 5", "min_seed: Extra inputs are not permitted"),
        ("min_seeds = 1", "min_seeds: "),
        ('min_seeds = "5"', "min_seeds: "),
        ("max_regression = -0.1", "max_regression: "),
        ("max_regression = inf", "max_regression: "),
        ("max_regression = nan", "max_regression: "),
        ("min_seeds 5", "not valid TOML"),
    ],
)
def test_load_policy_rejects_invalid_files(
    tmp_path: Path, text: str, message: str
) -> None:
    path = tmp_path / "policy.toml"
    path.write_text(text)

    with pytest.raises(PolicyError, match=message):
        load_policy(path)


def test_config_check_names_missing_keys_and_accepts_declared_ones() -> None:
    evidence = ConfigComparisonEvidence(
        group_id="g",
        baseline_variant="a",
        candidate_variant="b",
        pairs=[
            PairConfigDifferences(
                seed=1,
                baseline_run_id="a-1",
                candidate_run_id="b-1",
                config_recorded=True,
                differences=[
                    ConfigDifference(
                        key="dropout",
                        baseline_present=False,
                        candidate_present=True,
                        candidate_value=0.1,
                    )
                ],
            )
        ],
        differing_keys=["dropout"],
    )

    check_config_differences(evidence, ["dropout"])
    with pytest.raises(PolicyError, match=r"dropout \(missing → 0.1 at seed 1"):
        check_config_differences(evidence, ["lr"])
