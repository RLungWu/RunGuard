"""Train small classifiers on the public UCI digits data over several seeds.

Each seed fixes both the train/test split and the weight initialisation, and
every variant uses the same seeds, so runs with the same seed can be paired.
"""

import argparse
import json
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import sklearn
from sklearn.datasets import load_digits
from sklearn.exceptions import ConvergenceWarning
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier

BASELINE = {"hidden_units": 32, "weight_decay": 0.0001, "epochs": 30}
VARIANTS: dict[str, dict[str, Any]] = {
    "baseline": BASELINE,
    "wider": {**BASELINE, "hidden_units": 64},
    "more-decay": {**BASELINE, "weight_decay": 0.01},
    "fewer-epochs": {**BASELINE, "epochs": 10},
}


def train(job: tuple[str, int]) -> dict[str, Any]:
    variant, seed = job
    config = VARIANTS[variant]
    features, labels = load_digits(return_X_y=True)
    x_train, x_test, y_train, y_test = train_test_split(
        features / 16.0, labels, test_size=0.3, random_state=seed, stratify=labels
    )
    model = MLPClassifier(
        hidden_layer_sizes=(config["hidden_units"],),
        alpha=config["weight_decay"],
        max_iter=config["epochs"],
        random_state=seed,
    )
    with warnings.catch_warnings():
        # Training stops after a fixed number of epochs by design.
        warnings.simplefilter("ignore", ConvergenceWarning)
        model.fit(x_train, y_train)

    return {
        "run_id": f"{variant}-seed-{seed}",
        "variant": variant,
        "seed": seed,
        "config": {"values": config},
        "metrics": [],
        "summary_metrics": {"test_accuracy": float(model.score(x_test, y_test))},
        "source_metadata": {"scikit_learn": sklearn.__version__},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=10, help="number of seeds")
    parser.add_argument("--output", type=Path, default=Path("runs.json"))
    args = parser.parse_args()

    jobs = [(variant, seed) for variant in VARIANTS for seed in range(args.seeds)]
    with ProcessPoolExecutor(max_workers=4) as pool:
        runs = list(pool.map(train, jobs))

    group = {"group_id": "digits-mlp", "runs": runs}
    args.output.write_text(json.dumps(group, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(runs)} runs to {args.output}")


if __name__ == "__main__":
    main()
