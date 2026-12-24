"""The committed example runs must keep giving the documented verdicts."""

import json
from pathlib import Path

import pytest

from runguard.cli.main import main

EXAMPLE_DIR = Path(__file__).parents[2] / "examples" / "digits"


@pytest.mark.parametrize(
    ("runs", "candidate", "key", "exit_code", "expected"),
    [
        (
            "runs-5-seeds.json",
            "wider",
            "hidden_units",
            0,
            "WARN: average +0.02222, 4/5 seeds improved, but 5 seeds are not "
            "enough evidence (policy requires 10)\n",
        ),
        (
            "runs.json",
            "wider",
            "hidden_units",
            0,
            "PASS: average +0.02519, 9/10 seeds improved; 95% interval "
            "[+0.01391, +0.03646] is above zero\n",
        ),
        (
            "runs.json",
            "fewer-epochs",
            "epochs",
            1,
            "FAIL: average is worse by 0.2315, more than the allowed 0; "
            "0/10 seeds improved; 95% interval [-0.2615, -0.2014] is below zero\n",
        ),
    ],
)
def test_example_verdicts(
    capsys, runs: str, candidate: str, key: str, exit_code: int, expected: str
) -> None:
    code = 0
    try:
        main(
            [
                "compare",
                "--input",
                str(EXAMPLE_DIR / runs),
                "--baseline",
                "baseline",
                "--candidate",
                candidate,
                "--metric",
                "test_accuracy",
                "--allow-config-diff",
                key,
                "--policy",
                str(EXAMPLE_DIR / "runguard.toml"),
            ]
        )
    except SystemExit as error:
        code = int(error.code or 0)

    assert code == exit_code
    assert capsys.readouterr().out.startswith(expected)


def test_five_seed_runs_are_the_first_five_of_the_full_experiment() -> None:
    full, small = (
        json.loads((EXAMPLE_DIR / name).read_text(encoding="utf-8"))["runs"]
        for name in ("runs.json", "runs-5-seeds.json")
    )

    assert small == [run for run in full if run["seed"] < 5]
