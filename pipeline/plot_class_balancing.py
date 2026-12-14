"""Render class-balancing figure from aggregate metrics only."""
import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def render(directory):
    target = directory / "balancing_comparison.png"
    if target.exists():
        raise FileExistsError(target)
    with (directory / "analyte_metrics.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    summary = json.loads((directory / "results.json").read_text())["summary"]
    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 5), layout="constrained")
    colors = ["#46566c", "#007966", "#bb541d"]
    short = ["Baseline", "Square-root inverse", "Full inverse"]
    for (arm, result), name, color, offset in zip(summary.items(), short, colors, [-.24, 0, .24]):
        subset = [r for r in rows if r["arm"] == arm]
        left.scatter([float(r["macro_f1"]) for r in subset], np.arange(len(subset))+offset,
                     label=name, color=color, s=28)
        values = [result[k] for k in ["modal_recall", "minority_recall", "individual_accuracy"]]
        right.bar(np.arange(3)+offset, values, width=.22, color=color)
    left.set_yticks(range(len(subset)), [r["analyte"] for r in subset])
    left.invert_yaxis()
    left.set(xlim=(0, 1), xlabel="Macro F1 across observed levels", title="Exact reagent-pad classification")
    right.set_xticks(range(3), ["Modal-class\nrecall", "Minority-class\nrecall", "Overall\naccuracy"])
    right.set(ylim=(0, 1), ylabel="Proportion of readings", title="Pooled development performance")
    for ax in (left, right):
        ax.spines[["top", "right"]].set_visible(False)
    left.legend(loc="lower right", fontsize=8)
    fig.savefig(target, dpi=220)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    render(parser.parse_args().directory)
