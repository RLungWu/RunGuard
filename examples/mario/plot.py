"""Draw the paired Mario results as two PNG files next to the runs file."""

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

COLORS = {"normal": "#257de0", "extreme": "#f47230"}
NAMES = {"normal": "Normal", "extreme": "Extreme"}
# Different sizes keep both dots visible when their values are nearly equal.
SIZES = {"normal": 150, "extreme": 60}
INK, MUTED, GRID, LINK = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
FONTS = ["Heiti TC", "Noto Sans CJK TC", "Microsoft JhengHei", "Arial Unicode MS"]


def draw(
    values: dict[str, dict[int, float]],
    title: str,
    subtitle: str,
    axis_label: str,
    path: Path,
) -> None:
    seeds = sorted(values["normal"])
    figure, axes = plt.subplots(figsize=(8, 5.6), dpi=200)
    figure.subplots_adjust(left=0.1, right=0.96, top=0.79, bottom=0.12)

    for row, seed in enumerate(seeds):
        ends = [values[mode][seed] for mode in COLORS]
        axes.plot(ends, [row, row], color=LINK, linewidth=2, zorder=1)
    for mode, color in COLORS.items():
        axes.scatter(
            [values[mode][seed] for seed in seeds],
            range(len(seeds)),
            s=SIZES[mode],
            color=color,
            edgecolor="white",
            linewidth=1.5,
            label=NAMES[mode],
            zorder=2,
        )

    axes.set_yticks(range(len(seeds)), [f"seed {seed}" for seed in seeds])
    axes.invert_yaxis()
    axes.xaxis.set_major_formatter(lambda value, _: f"{value:,.0f}")
    axes.grid(axis="x", color=GRID, linewidth=0.8)
    axes.set_axisbelow(True)
    axes.spines[:].set_visible(False)
    axes.tick_params(length=0, colors=MUTED, labelsize=10)
    axes.set_xlabel(axis_label, color=MUTED, fontsize=10)
    figure.text(0.03, 0.945, title, color=INK, fontsize=15)
    figure.text(0.03, 0.9, subtitle, color=MUTED, fontsize=10.5)
    axes.legend(
        loc="lower left",
        bbox_to_anchor=(-0.02, 1.0),
        ncols=2,
        frameon=False,
        labelcolor=MUTED,
        handletextpad=0.2,
        columnspacing=1.2,
    )
    figure.savefig(path, facecolor="white")
    plt.close(figure)
    print(f"Wrote {path}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path)
    args = parser.parse_args()
    installed = set(font_manager.get_font_names())
    plt.rcParams["font.family"] = [name for name in FONTS if name in installed]
    plt.rcParams["axes.unicode_minus"] = False

    runs = json.loads(args.runs.read_text())["runs"]

    def values(metric: str) -> dict[str, dict[int, float]]:
        return {
            mode: {
                run["seed"]: run["summary_metrics"][metric]
                for run in runs
                if run["variant"] == mode
            }
            for mode in COLORS
        }

    distance = values("mean_max_x_pos")
    wins = sum(
        distance["extreme"][s] > distance["normal"][s] for s in distance["normal"]
    )
    count = len(distance["normal"])
    draw(
        distance,
        f"{count} 個 seeds 中，Extreme 只有 {wins} 個走得比較遠",
        "每個點是同一個模型評估 10 場的平均最遠位置；每次訓練 8,000 步",
        "平均最遠位置 x_pos（起點為 40，越右越好）",
        args.runs.parent / "distance.png",
    )
    draw(
        values("mean_extreme_score"),
        "用 Extreme 自己的計分，也看不出 Extreme 比較高分",
        "兩種模式訓練出的模型，都用 Extreme 的獎勵規則重新計分；10 場平均",
        "Extreme 計分（越右越好）",
        args.runs.parent / "extreme-score.png",
    )


if __name__ == "__main__":
    main()
