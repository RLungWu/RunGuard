# Super Mario case study

**Status: tried once with a short budget to exercise RunGuard.** With 8,000 steps
per run and ten seeds, `extreme` was worse (FAIL: average -180.2, 2/10 seeds
improved). That describes very early training only, not the original project's
much longer runs.

An earlier course project concluded that an "extreme" reward scale teaches a
DQN to play Super Mario Bros faster than a "normal" one. It compared one saved
model per mode, each evaluated in one episode. This example repeats the
comparison with paired seeds so that RunGuard can judge it.

| Item | Choice |
| --- | --- |
| Baseline and candidate | `normal` and `extreme` in [`rewards.py`](rewards.py) |
| Metric | `mean_max_x_pos`: furthest position, averaged over 10 evaluation episodes |
| Training budget | The same number of agent steps for every run |
| Evaluated model | The final one, never the best one seen during training |

Shaped reward totals are not used as a metric because the two modes score the
same behaviour differently.

## Changes from the original project

* Replay stores the reward of each step, not the running total of the episode.
* Distance and momentum tracking restart with every episode.
* The death penalty is applied when Mario dies. The original compared life
  counters, which do not change before the episode ends, and assumed three
  starting lives where the game reports two, so it penalised the first step
  of every episode instead.
* Training and evaluation use the same frame skip and pick actions the same way.
* Exploration decreases with steps instead of episodes, the network has no batch
  normalisation, and stopping an idle episode does not count as an outcome.

The learning rate and the other DQN settings are the original ones and have not
been tuned.

## Run

Use a separate environment: the emulator needs NumPy 1.x and a C++ compiler.

```bash
python3.11 -m venv mario-env
mario-env/bin/pip install "numpy<2" torch gym-super-mario-bros==7.4.0 opencv-python-headless
mario-env/bin/python examples/mario/train.py --steps 200000 --device mps --output mario-runs
```

Use `--device cuda` or `--device cpu` on other machines. Finished runs are
skipped when the command is repeated, so it can be interrupted.

```bash
runguard compare --input mario-runs/runs.json --input-format canonical \
  --baseline normal --candidate extreme --metric mean_max_x_pos \
  --allow-config-diff reward_mode
```

To replay the saved models, score them on both reward scales, and draw the
figures (this also needs `matplotlib`):

```bash
mario-env/bin/python examples/mario/inspect_policies.py --output examples/mario/results/runs.json
mario-env/bin/python examples/mario/plot.py examples/mario/results/runs.json
```

[`results/`](results) holds the short run described above, and
[`ARTICLE.zh-TW.md`](ARTICLE.zh-TW.md) is a draft write-up in Chinese.

On an Apple M5 with four workers, training ran at about 790 steps per second in
total, measured over 14,000 steps per run.
