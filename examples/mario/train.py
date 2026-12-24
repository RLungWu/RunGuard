"""Train a small DQN on Super Mario Bros 1-1 with two reward scales, per seed.

A seed fixes the initial weights, exploration, and replay sampling. Both modes
use the same seeds and the same number of agent steps, so runs can be paired.
Finished runs are kept in the output directory and skipped when restarted.
"""

import argparse
import json
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import torch
from gym_super_mario_bros import SuperMarioBrosEnv
from gym_super_mario_bros.actions import SIMPLE_MOVEMENT
from nes_py.wrappers import JoypadSpace
from rewards import MODES, ShapedReward
from torch import nn

CONFIG: dict[str, Any] = {
    "learning_rate": 0.005,
    "batch_size": 64,
    "gamma": 0.99,
    "replay_size": 50_000,
    "target_update": 100,
    "train_every": 4,
    "frame_skip": 2,
    "stagnation_steps": 300,
    "epsilon_start": 1.0,
    "epsilon_end": 0.1,
    "exploration_fraction": 0.5,
    "eval_episodes": 10,
    "eval_epsilon": 0.05,
}


class ResidualBlock(nn.Module):
    def __init__(self, inputs: int, outputs: int) -> None:
        super().__init__()
        self.body = nn.Sequential(
            nn.Conv2d(inputs, outputs, 3, stride=2, padding=1),
            nn.LeakyReLU(),
            nn.Conv2d(outputs, outputs, 3, padding=1),
        )
        self.shortcut = nn.Conv2d(inputs, outputs, 1, stride=2)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return nn.functional.leaky_relu(self.body(x) + self.shortcut(x))


def build_network() -> nn.Module:
    # No batch normalisation: it behaves differently for one frame and a batch.
    return nn.Sequential(
        nn.Conv2d(1, 24, 4, stride=4),
        nn.LeakyReLU(),
        ResidualBlock(24, 48),
        ResidualBlock(48, 96),
        nn.AdaptiveAvgPool2d(1),
        nn.Flatten(),
        nn.Linear(96, len(SIMPLE_MOVEMENT)),
    )


class Mario:
    """World 1-1 with the same frame skip for training and evaluation."""

    def __init__(self, config: dict[str, Any]) -> None:
        self.game = SuperMarioBrosEnv(target=(1, 1))
        self.env = JoypadSpace(self.game, SIMPLE_MOVEMENT)
        self.config = config
        self.info: dict[str, Any] = {}
        self.idle_steps = 0

    def reset(self) -> np.ndarray:
        frame = self.env.reset()
        self.info = self.game._get_info()
        self.idle_steps = 0
        return self._observe(frame)

    def step(self, action: int) -> tuple[np.ndarray, float, bool, bool]:
        """Return the frame, game reward, game over, and stopped for idling."""
        x_before = self.info["x_pos"]
        reward = 0.0
        done = False
        for _ in range(self.config["frame_skip"]):
            frame, frame_reward, done, self.info = self.env.step(action)
            reward += frame_reward
            if done:
                break
        moved = self.info["x_pos"] != x_before
        self.idle_steps = 0 if moved else self.idle_steps + 1
        idle = self.idle_steps >= self.config["stagnation_steps"]
        return self._observe(frame), reward, done, idle and not done

    @staticmethod
    def _observe(frame: np.ndarray) -> np.ndarray:
        return cv2.resize(cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY), (84, 84))


class Replay:
    def __init__(self, size: int) -> None:
        self.states = np.zeros((size, 1, 84, 84), dtype=np.uint8)
        self.next_states = np.zeros_like(self.states)
        self.actions = np.zeros(size, dtype=np.int64)
        self.rewards = np.zeros(size, dtype=np.float32)
        self.terminal = np.zeros(size, dtype=np.float32)
        self.count = 0

    def add(
        self,
        state: np.ndarray,
        action: int,
        reward: float,
        next_state: np.ndarray,
        terminal: bool,
    ) -> None:
        slot = self.count % len(self.actions)
        self.states[slot, 0] = state
        self.next_states[slot, 0] = next_state
        self.actions[slot] = action
        self.rewards[slot] = reward
        self.terminal[slot] = terminal
        self.count += 1

    def sample(self, rng: np.random.Generator, size: int) -> list[torch.Tensor]:
        rows = rng.integers(0, min(self.count, len(self.actions)), size=size)
        return [
            torch.from_numpy(self.states[rows]).float() / 255,
            torch.from_numpy(self.actions[rows]),
            torch.from_numpy(self.rewards[rows]),
            torch.from_numpy(self.next_states[rows]).float() / 255,
            torch.from_numpy(self.terminal[rows]),
        ]


def choose_action(
    network: nn.Module, state: np.ndarray, epsilon: float, rng: np.random.Generator
) -> int:
    if rng.random() < epsilon:
        return int(rng.integers(len(SIMPLE_MOVEMENT)))
    with torch.no_grad():
        values = network(torch.from_numpy(state)[None, None].float() / 255)
    return int(values.argmax())


def evaluate(network: nn.Module, config: dict[str, Any], seed: int) -> list[int]:
    """Furthest position per episode. A little noise keeps episodes different."""
    mario = Mario(config)
    rng = np.random.default_rng([seed, 1])
    distances = []
    for _ in range(config["eval_episodes"]):
        state = mario.reset()
        furthest = mario.info["x_pos"]
        over = False
        while not over:
            action = choose_action(network, state, config["eval_epsilon"], rng)
            state, _, done, idle = mario.step(action)
            furthest = max(furthest, mario.info["x_pos"])
            over = done or idle
        distances.append(int(furthest))
    mario.env.close()
    return distances


def run_config(mode: str, steps: int, device: str) -> dict[str, Any]:
    return {**CONFIG, "steps": steps, "device": device, "reward_mode": mode}


def train(
    mode: str, seed: int, steps: int, device: str, output: Path
) -> dict[str, Any]:
    torch.set_num_threads(1)
    torch.manual_seed(seed)
    rng = np.random.default_rng([seed, 0])
    config = run_config(mode, steps, device)

    # Single frames are fastest on the CPU, so a copy of the network acts there.
    actor = build_network()
    network = build_network().to(device)
    network.load_state_dict(actor.state_dict())
    target = build_network().to(device)
    target.load_state_dict(network.state_dict())
    optimizer = torch.optim.Adam(network.parameters(), lr=config["learning_rate"])
    replay = Replay(config["replay_size"])
    mario = Mario(config)
    state = mario.reset()
    shaped = ShapedReward(mode, mario.info)
    exploration_steps = steps * config["exploration_fraction"]
    updates = 0
    episodes = 0

    started = time.perf_counter()
    for step in range(steps):
        progress = min(1.0, step / exploration_steps)
        epsilon = config["epsilon_start"] + progress * (
            config["epsilon_end"] - config["epsilon_start"]
        )
        action = choose_action(actor, state, epsilon, rng)
        next_state, game_reward, done, idle = mario.step(action)
        reward = shaped.step(mario.info, game_reward, done)
        # Idling is a time limit, not an outcome, so its value is not cut to zero.
        replay.add(state, action, reward, next_state, done)
        state = next_state
        if done or idle:
            episodes += 1
            state = mario.reset()
            shaped = ShapedReward(mode, mario.info)

        if replay.count >= config["batch_size"] and step % config["train_every"] == 0:
            if updates % config["target_update"] == 0:
                target.load_state_dict(network.state_dict())
            batch = replay.sample(rng, config["batch_size"])
            states, actions, rewards, next_states, terminal = (
                part.to(device) for part in batch
            )
            with torch.no_grad():
                future = target(next_states).max(dim=1).values
                goal = rewards + config["gamma"] * future * (1 - terminal)
            chosen = network(states).gather(1, actions[:, None]).squeeze(1)
            loss = nn.functional.mse_loss(chosen, goal)
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            weights = nn.utils.parameters_to_vector(network.parameters())
            nn.utils.vector_to_parameters(weights.detach().cpu(), actor.parameters())
            updates += 1
    train_seconds = time.perf_counter() - started
    mario.env.close()

    distances = evaluate(actor, config, seed)
    run_id = f"{mode}-seed-{seed}"
    run = {
        "run_id": run_id,
        "variant": mode,
        "seed": seed,
        "config": {"values": config},
        "metrics": [],
        "summary_metrics": {"mean_max_x_pos": float(np.mean(distances))},
        "source_metadata": {
            "eval_max_x_pos": distances,
            "training_episodes": episodes,
            "train_seconds": round(train_seconds, 1),
            "total_seconds": round(time.perf_counter() - started, 1),
            "torch": torch.__version__,
        },
    }
    torch.save(actor.state_dict(), output / f"{run_id}.pt")
    (output / f"{run_id}.json").write_text(json.dumps(run, indent=2) + "\n")
    return run


def load_finished(path: Path, config: dict[str, Any]) -> dict[str, Any] | None:
    if not path.exists():
        return None
    run = json.loads(path.read_text())
    if run["config"]["values"] != config:
        raise SystemExit(f"{path} has another config; use a new --output directory")
    return run


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=10, help="number of seeds")
    parser.add_argument("--steps", type=int, required=True, help="agent steps per run")
    parser.add_argument("--device", choices=("cpu", "mps", "cuda"), default="cpu")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--output", type=Path, default=Path("mario-runs"))
    args = parser.parse_args()

    args.output.mkdir(parents=True, exist_ok=True)
    runs = {}
    jobs = []
    for seed in range(args.seeds):
        for mode in MODES:
            run_id = f"{mode}-seed-{seed}"
            config = run_config(mode, args.steps, args.device)
            finished = load_finished(args.output / f"{run_id}.json", config)
            if finished:
                runs[run_id] = finished
            else:
                jobs.append((mode, seed, args.steps, args.device, args.output))

    context = multiprocessing.get_context("spawn")
    with ProcessPoolExecutor(args.workers, mp_context=context) as pool:
        for future in as_completed([pool.submit(train, *job) for job in jobs]):
            run = future.result()
            runs[run["run_id"]] = run
            distance = run["summary_metrics"]["mean_max_x_pos"]
            seconds = run["source_metadata"]["total_seconds"]
            print(f"{run['run_id']}: {distance:.0f} ({seconds:.0f}s)", flush=True)

    group = {"group_id": "mario-dqn", "runs": [runs[key] for key in sorted(runs)]}
    path = args.output / "runs.json"
    path.write_text(json.dumps(group, indent=2) + "\n")
    print(f"Wrote {len(runs)} runs to {path}")


if __name__ == "__main__":
    main()
