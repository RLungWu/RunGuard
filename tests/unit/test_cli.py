import json
from pathlib import Path

import pytest

from runguard.cli.main import main

FIXTURES_DIR = Path(__file__).parents[1] / "fixtures"
CANONICAL_FIXTURE = FIXTURES_DIR / "canonical-experiment.json"
LOWER_IS_BETTER_FIXTURE = FIXTURES_DIR / "lower-is-better-experiment.json"
UNPAIRED_FIXTURE = FIXTURES_DIR / "unpaired-comparison.json"
BENCHMARKS_DIR = FIXTURES_DIR / "benchmarks"
CHECKPOINT_FIXTURE = BENCHMARKS_DIR / "checkpoint-dependent.json"
STABLE_FIXTURE = BENCHMARKS_DIR / "stable-small-improvement.json"


def test_cli_main_output(capsys) -> None:
    main(
        [
            "compare",
            "--input",
            str(CANONICAL_FIXTURE),
            "--baseline",
            "baseline",
            "--candidate",
            "candidate",
            "--metric",
            "val_f1",
            "--pair-by",
            "seed",
            "--allow-config-diff",
            "learning_rate",
        ]
    )

    captured = capsys.readouterr()

    assert captured.out == (
        "WARN: average +0.02, 1/1 seeds improved, but 1 seed is not enough "
        "evidence (policy requires 10)\n"
        "\n"
        "Policy: at least 10 seeds, allowed regression 0\n"
        "Config differences: learning_rate (declared as intended)\n"
        "Comparison: baseline → candidate\n"
        "Metric: val_f1\n"
        "Value source: summary\n"
        "Direction: higher-is-better\n"
        "Paired runs: 1\n"
        "Mean paired difference: +0.020000\n"
        "Median paired difference: +0.020000\n"
        "Positive pairs: 1/1 (100.00%)\n"
        "\n"
        "Evidence (direction-aware improvement):\n"
        "Mean improvement: +0.020000\n"
        "Median improvement: +0.020000\n"
        "Mean minus median: +0.000000\n"
        "Paired t interval: insufficient evidence (fewer-than-two-pairs)\n"
        "Bootstrap interval: insufficient evidence (fewer-than-two-pairs)\n"
        "Effect size (d_z): insufficient evidence (fewer-than-two-pairs)\n"
        "Largest leave-one-pair-out change: insufficient evidence "
        "(fewer-than-two-pairs)\n"
        "\n"
        "Pairs:\n"
        "- seed 1: baseline-seed-1 → candidate-seed-1: improvement +0.020000\n"
        "\n"
        "Limitations:\n"
        "- Seed pairing does not verify dataset, code revision, or configuration "
        "comparability between baseline and candidate runs.\n"
        "- The paired t interval assumes roughly normal differences; it cannot "
        "reflect a rare failure that is absent from the observed seeds.\n"
        "- Percentile bootstrap intervals can be discrete or unstable with few "
        "paired observations.\n"
        "- Leave-one-pair-out changes are descriptive influence measurements; they "
        "do not label outliers or establish that one seed dominates the result.\n"
        "- Summary metrics are source-reported values; no checkpoint selection "
        "policy was applied.\n"
    )


def test_cli_reports_unpaired_seed_error(capsys) -> None:
    with pytest.raises(SystemExit) as error:
        main(
            [
                "compare",
                "--input",
                str(UNPAIRED_FIXTURE),
                "--input-format",
                "m0",
                "--group-id",
                "unpaired-experiment",
                "--baseline",
                "baseline",
                "--candidate",
                "candidate",
                "--metric",
                "val_f1",
                "--pair-by",
                "seed",
            ]
        )

    captured = capsys.readouterr()

    assert error.value.code == 2
    assert captured.out == ""
    assert "error: Unpaired seeds; missing candidate seeds: [2]" in captured.err


def test_cli_reports_lower_is_better_improvement(capsys) -> None:
    main(
        [
            "compare",
            "--input",
            str(LOWER_IS_BETTER_FIXTURE),
            "--baseline",
            "baseline",
            "--candidate",
            "candidate",
            "--metric",
            "val_loss",
            "--pair-by",
            "seed",
            "--direction",
            "lower-is-better",
        ]
    )

    captured = capsys.readouterr()

    assert (
        "Comparison: baseline → candidate\n"
        "Metric: val_loss\n"
        "Value source: summary\n"
        "Direction: lower-is-better\n"
        "Paired runs: 1\n"
        "Mean paired difference: -0.050000\n"
        "Median paired difference: -0.050000\n"
        "Positive pairs: 1/1 (100.00%)\n"
    ) in captured.out
    # The raw difference is negative, but the direction-aware improvement is not.
    assert "Mean improvement: +0.050000\n" in captured.out


def _compare_args(path: Path, metric: str, *extra: str) -> list[str]:
    return [
        "compare",
        "--input",
        str(path),
        "--baseline",
        "baseline",
        "--candidate",
        "candidate",
        "--metric",
        metric,
        "--allow-config-diff",
        "augmentation",
        *extra,
    ]


def test_cli_reports_bootstrap_parameters_and_influence(capsys) -> None:
    main(_compare_args(STABLE_FIXTURE, "val_f1", "--random-seed", "11"))

    out = capsys.readouterr().out

    assert "95% paired t interval for the mean: [+0." in out
    assert "95% percentile bootstrap interval for the mean: [+0." in out
    assert "(10000 resamples, random seed 11)" in out
    assert "Effect size (d_z): +" in out
    assert "Largest leave-one-pair-out change: " in out
    assert "at seed 6 " in out
    assert "- seed 10: baseline-seed-10 → candidate-seed-10: " in out


def test_cli_selects_checkpoint_and_shows_steps(capsys) -> None:
    with pytest.raises(SystemExit) as error:
        main(
            _compare_args(
                CHECKPOINT_FIXTURE,
                "val_loss",
                "--direction",
                "lower-is-better",
                "--value-source",
                "history",
                "--checkpoint",
                "final",
            )
        )

    assert error.value.code == 1

    out = capsys.readouterr().out

    assert "Value source: history\nCheckpoint policy: final\n" in out
    assert "- seed 1: baseline-seed-1 @ step 30 → candidate-seed-1 @ step 30: " in out
    assert "Positive pairs: 0/10 (0.00%)" in out
    assert "'final' checkpoint policy" in out


@pytest.mark.parametrize(
    ("extra", "message"),
    [
        (["--checkpoint", "best"], "do not take a checkpoint policy"),
        (["--value-source", "history"], "require a checkpoint policy"),
        (["--resamples", "0"], "Invalid bootstrap configuration"),
    ],
)
def test_cli_rejects_invalid_evidence_options(
    capsys, extra: list[str], message: str
) -> None:
    with pytest.raises(SystemExit) as error:
        main(_compare_args(STABLE_FIXTURE, "val_f1", *extra))

    captured = capsys.readouterr()
    assert error.value.code == 2
    assert captured.out == ""
    assert message in captured.err


def test_cli_json_output_is_marked_experimental(capsys) -> None:
    main(
        _compare_args(
            CHECKPOINT_FIXTURE,
            "val_loss",
            "--direction",
            "lower-is-better",
            "--value-source",
            "history",
            "--checkpoint",
            "best",
            "--format",
            "json",
            "--random-seed",
            "5",
            "--resamples",
            "200",
            "--confidence-level",
            "0.9",
        )
    )

    document = json.loads(capsys.readouterr().out)

    assert document["format"] == "runguard.paired-evidence"
    assert document["stability"] == "experimental"
    evidence = document["evidence"]
    assert evidence["value_source"] == "history"
    assert evidence["checkpoint_policy"] == "best"
    assert evidence["sample_size"] == 10
    assert evidence["mean_interval"]["method"] == "paired-t"
    assert evidence["mean_interval"]["confidence_level"] == 0.9
    assert evidence["bootstrap"]["config"] == {
        "confidence_level": 0.9,
        "resamples": 200,
        "random_seed": 5,
        "method": "percentile",
        "statistic": "mean",
    }
    assert {(p["baseline_step"], p["candidate_step"]) for p in evidence["pairs"]} == {
        (30, 20)
    }
    assert document["decision"]["verdict"] == "pass"
    assert document["decision"]["policy"]["min_seeds"] == 10
    # The decision stays separate; the evidence itself draws no conclusion.
    conclusion_fields = {"decision", "severity", "verdict", "finding"}
    assert not set(evidence) & conclusion_fields


def test_cli_leads_with_verdict_and_intended_config_difference(capsys) -> None:
    main(_compare_args(STABLE_FIXTURE, "val_f1"))

    out = capsys.readouterr().out

    assert out.startswith("PASS: average +0.0101, 10/10 seeds improved; 95% interval [")
    assert "Config differences: augmentation (declared as intended)\n" in out


def test_cli_applies_policy_file(capsys, tmp_path: Path) -> None:
    policy = tmp_path / "policy.toml"
    policy.write_text("min_seeds = 20\nmax_regression = 0.005\n")

    main(_compare_args(STABLE_FIXTURE, "val_f1", "--policy", str(policy)))

    out = capsys.readouterr().out
    assert out.startswith("WARN: ")
    assert "(policy requires 20)" in out
    assert "Policy: at least 20 seeds, allowed regression 0.005\n" in out


def test_cli_rejects_undeclared_config_difference(capsys) -> None:
    path = BENCHMARKS_DIR / "incompatible-config.json"
    with pytest.raises(SystemExit) as error:
        main(_compare_args(path, "val_f1"))

    captured = capsys.readouterr()
    assert error.value.code == 2
    assert captured.out == ""
    assert (
        "undeclared keys: dataset ('imagenet-v1' → 'imagenet-v2' at seed 1, "
        "10/10 pairs)" in captured.err
    )


def test_cli_says_when_config_cannot_be_checked(capsys) -> None:
    main(_compare_args(FIXTURES_DIR / "stable-improvement.json", "val_f1"))

    out = capsys.readouterr().out
    assert "Config differences: not checked, the runs record no config\n" in out


@pytest.mark.parametrize("option", ["--input", "--policy"])
def test_cli_reports_missing_file_as_invalid_input(capsys, option: str) -> None:
    # Exit code 1 is reserved for FAIL, so a missing file must not use it.
    with pytest.raises(SystemExit) as error:
        main(_compare_args(STABLE_FIXTURE, "val_f1", option, "does-not-exist"))

    assert error.value.code == 2
    assert "does-not-exist" in capsys.readouterr().err


def test_cli_json_records_config_check_and_all_allowed_keys(
    capsys, tmp_path: Path
) -> None:
    policy = tmp_path / "policy.toml"
    policy.write_text('allowed_config_differences = ["output_dir"]\n')

    main(
        _compare_args(
            STABLE_FIXTURE, "val_f1", "--policy", str(policy), "--format", "json"
        )
    )

    document = json.loads(capsys.readouterr().out)
    assert document["decision"]["policy"]["allowed_config_differences"] == [
        "augmentation",
        "output_dir",
    ]
    assert document["config_check"]["differing_keys"] == ["augmentation"]
    pairs = document["config_check"]["pairs"]
    assert len(pairs) == 10
    assert all(pair["config_recorded"] for pair in pairs)
    assert pairs[0]["differences"][0]["candidate_value"] == "mixup"


def test_cli_json_shows_when_config_was_not_checked(capsys) -> None:
    path = FIXTURES_DIR / "stable-improvement.json"
    main(_compare_args(path, "val_f1", "--format", "json"))

    check = json.loads(capsys.readouterr().out)["config_check"]
    assert check["differing_keys"] == []
    assert [pair["config_recorded"] for pair in check["pairs"]] == [False] * 3
