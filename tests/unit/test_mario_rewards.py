import importlib.util
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

SCRIPT = Path(__file__).parents[2] / "examples" / "mario" / "rewards.py"
START = {
    "x_pos": 40,
    "y_pos": 79,
    "coins": 0,
    "score": 0,
    "life": 2,
    "time": 400,
    "flag_get": False,
}


@pytest.fixture(scope="module")
def rewards() -> ModuleType:
    spec = importlib.util.spec_from_file_location("mario_rewards", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def score(rewards: ModuleType, mode: str, done: bool = False, **change: Any) -> float:
    return rewards.ShapedReward(mode, START).step({**START, **change}, 0.0, done)


def test_modes_define_the_same_rules(rewards: ModuleType) -> None:
    assert rewards.MODES["normal"].keys() == rewards.MODES["extreme"].keys()


@pytest.mark.parametrize(
    ("change", "normal", "extreme"),
    [
        ({"x_pos": 42}, 31, 101),
        ({"x_pos": 38}, -25, -80),
        ({}, -20, -50),
        ({"x_pos": 48}, 49, 154),
    ],
)
def test_single_step(
    rewards: ModuleType, change: dict[str, Any], normal: float, extreme: float
) -> None:
    assert score(rewards, "normal", **change) == normal
    assert score(rewards, "extreme", **change) == extreme


def test_reward_is_per_step_not_cumulative(rewards: ModuleType) -> None:
    shaped = rewards.ShapedReward("normal", START)
    first = shaped.step({**START, "x_pos": 42}, 0.0, False)
    second = shaped.step({**START, "x_pos": 44}, 0.0, False)
    assert first == second


def test_new_distance_is_paid_once_and_resets_per_episode(rewards: ModuleType) -> None:
    shaped = rewards.ShapedReward("normal", START)
    forward = {**START, "x_pos": 42}
    first = shaped.step(forward, 0.0, False)
    shaped.step(START, 0.0, False)
    assert shaped.step(forward, 0.0, False) == first - 1
    assert score(rewards, "normal", x_pos=42) == first


def test_momentum_needs_five_forward_steps(rewards: ModuleType) -> None:
    shaped = rewards.ShapedReward("normal", START)
    steps = [
        shaped.step({**START, "x_pos": 40 + 2 * i}, 0.0, False) for i in range(1, 6)
    ]
    assert steps == [31, 31, 31, 31, 51]


def test_ending_without_the_flag_is_a_death(rewards: ModuleType) -> None:
    assert score(rewards, "normal", done=True) == -320
    assert score(rewards, "normal", done=True, flag_get=True) == 1780
