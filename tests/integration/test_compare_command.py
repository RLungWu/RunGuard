import subprocess
from pathlib import Path

FIXTURES_DIR = Path(__file__).parents[1] / "fixtures"
CANONICAL_FIXTURE = FIXTURES_DIR / "canonical-experiment.json"


def test_compare_command_runs_end_to_end() -> None:
    result = subprocess.run(
        [
            "runguard",
            "compare",
            "--input",
            str(CANONICAL_FIXTURE),
            "--baseline",
            "baseline",
            "--candidate",
            "candidate",
            "--metric",
            "val_f1",
            "--allow-config-diff",
            "learning_rate",
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith(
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
    )
    assert "Bootstrap interval: insufficient evidence" in result.stdout
    assert result.stderr == ""


def test_failed_decision_exits_with_status_one() -> None:
    result = subprocess.run(
        [
            "runguard",
            "compare",
            "--input",
            str(FIXTURES_DIR / "benchmarks" / "stable-regression.json"),
            "--baseline",
            "baseline",
            "--candidate",
            "candidate",
            "--metric",
            "val_f1",
            "--allow-config-diff",
            "augmentation",
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 1, result.stderr
    assert result.stdout.startswith("FAIL: average is worse by 0.0103")
    assert result.stderr == ""
