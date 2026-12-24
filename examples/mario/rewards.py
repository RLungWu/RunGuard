"""Shaped rewards for Super Mario Bros, as per-step values.

Both modes use the same rules and differ only in the size of the rewards, so a
total from one mode cannot be compared with a total from the other.
"""

from collections.abc import Mapping
from typing import Any

MODES: dict[str, dict[str, float]] = {
    "normal": {
        "forward": 30,
        "backward": -25,
        "stagnation": -20,
        "jump": 3,
        "coin": 8,
        "score": 10,
        "extra_life": 100,
        "death": -300,
        "flag": 1000,
        "time_waste": -8,
        "speed": 15,
        "momentum": 20,
        "obstacle": 25,
        "slow_progress": -10,
    },
    "extreme": {
        "forward": 100,
        "backward": -80,
        "stagnation": -50,
        "jump": 10,
        "coin": 20,
        "score": 30,
        "extra_life": 300,
        "death": -500,
        "flag": 2000,
        "time_waste": -15,
        "speed": 50,
        "momentum": 60,
        "obstacle": 80,
        "slow_progress": -30,
    },
}

LEVEL_LENGTH = 3200
LEVEL_TIME = 400


class ShapedReward:
    """Scores the steps of one episode. Create a new one for every episode."""

    def __init__(self, mode: str, start: Mapping[str, Any]) -> None:
        self.weights = MODES[mode]
        self.previous = dict(start)
        self.furthest = start["x_pos"]
        self.forward_streak = 0

    def step(self, info: Mapping[str, Any], game_reward: float, done: bool) -> float:
        weights = self.weights
        before = self.previous
        dx = info["x_pos"] - before["x_pos"]
        dy = info["y_pos"] - before["y_pos"]

        total = game_reward + (info["coins"] - before["coins"]) * weights["coin"]
        if dx > 0:
            total += weights["forward"]
            self.forward_streak += 1
        else:
            total += weights["backward"] if dx < 0 else weights["stagnation"]
            self.forward_streak = 0
        if self.forward_streak >= 5:
            total += weights["momentum"]
        if dx > 5:
            total += weights["speed"]
        if dy > 0:
            total += weights["jump"]
        if dy > 20 and dx > 0:
            total += 5
        if dy < -10 and dx > 3:
            total += weights["obstacle"]
        if info["score"] > before["score"]:
            total += weights["score"]
        if info["life"] > before["life"]:
            total += weights["extra_life"]
        if before["time"] - info["time"] > 3:
            total += weights["time_waste"]

        if info["x_pos"] > self.furthest:
            total += (info["x_pos"] - self.furthest) * 0.5
            self.furthest = info["x_pos"]

        lead = info["x_pos"] / LEVEL_LENGTH - (1 - info["time"] / LEVEL_TIME)
        if lead > 0.1:
            total += 5
        elif lead < -0.2:
            total += weights["slow_progress"]

        if info["flag_get"]:
            total += weights["flag"] + info["time"] * 2
        elif done:
            # The episode ends while Mario is dying, before the life counter drops.
            total += weights["death"]

        self.previous = dict(info)
        return float(total)
