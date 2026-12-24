"""Replay saved Mario models to see what they do and score them on both scales.

The replay repeats the evaluation done after training, so the distances must
match the recorded ones. It adds the scores and actions to a copy of the runs.
"""

import argparse
import json
import multiprocessing
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import torch
from gym_super_mario_bros.actions import SIMPLE_MOVEMENT
from rewards import MODES, ShapedReward
from train import Mario, build_network, choose_action


def inspect(run: dict[str, Any], folder: Path) -> dict[str, Any]:
    torch.set_num_threads(1)
    config = run["config"]["values"]
    network = build_network()
    network.load_state_dict(torch.load(folder / f"{run['run_id']}.pt"))
    mario = Mario(config)
    rng = np.random.default_rng([run["seed"], 1])

    distances = []
    actions: Counter[int] = Counter()
    endings: Counter[str] = Counter()
    scores = dict.fromkeys(MODES, 0.0)
    for _ in range(config["eval_episodes"]):
        state = mario.reset()
        furthest = mario.info["x_pos"]
        shaped = {mode: ShapedReward(mode, mario.info) for mode in MODES}
        over = False
        while not over:
            action = choose_action(network, state, config["eval_epsilon"], rng)
            actions[action] += 1
            state, reward, done, idle = mario.step(action)
            furthest = max(furthest, mario.info["x_pos"])
            for mode in MODES:
                scores[mode] += shaped[mode].step(mario.info, reward, done)
            over = done or idle
        distances.append(int(furthest))
        if mario.info["flag_get"]:
            endings["flag"] += 1
        elif idle:
            endings["idle"] += 1
        else:
            endings["time_up" if mario.info["time"] == 0 else "death"] += 1

    if distances != run["source_metadata"]["eval_max_x_pos"]:
        raise SystemExit(f"{run['run_id']}: replay does not match the recorded run")

    total = sum(actions.values())
    for mode, score in scores.items():
        run["summary_metrics"][f"mean_{mode}_score"] = score / config["eval_episodes"]
    run["source_metadata"]["endings"] = dict(endings)
    run["source_metadata"]["action_share"] = {
        "+".join(buttons): round(actions[index] / total, 3)
        for index, buttons in enumerate(SIMPLE_MOVEMENT)
    }
    return run


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=Path, default=Path("mario-runs"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()

    group = json.loads((args.runs / "runs.json").read_text())
    context = multiprocessing.get_context("spawn")
    with ProcessPoolExecutor(args.workers, mp_context=context) as pool:
        jobs = [pool.submit(inspect, run, args.runs) for run in group["runs"]]
        group["runs"] = [job.result() for job in jobs]
    args.output.write_text(json.dumps(group, indent=2) + "\n")
    print(f"Wrote {len(group['runs'])} runs to {args.output}")


if __name__ == "__main__":
    main()
