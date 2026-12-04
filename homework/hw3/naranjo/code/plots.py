"""Convergence and scaling figures from the raw traces written by run_all.py.

Run from homework/hw3/naranjo:

    python code/plots.py                                # results/ -> fig/
    python code/plots.py --results results_smoke --fig fig_smoke

Figures (x-axis = objective evaluations, line = median over runs, band = IQR):

    convergence_rastrigin.png   one panel per dimension, log y
    convergence_rosenbrock.png  one panel per dimension, log y
    convergence_tsp.png         one panel per size; y = tour length / best tour any
                                method found on that instance (1.0 = best found)
    scaling.png                 final median [IQR] against problem size
"""
import argparse
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")                  # write files only; no window needed
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

# Same color and line style for a method in every figure. Metaheuristics use the
# first three categorical hues; baselines are neutral and dashed so they read as
# reference lines, not competitors.
STYLE = {
    "ga":            dict(label="GA",                       color="#257de0", ls="-"),
    "sa":            dict(label="Simulated annealing",      color="#f47230", ls="-"),
    "pso":           dict(label="PSO",                      color="#00b894", ls="-"),
    "random":        dict(label="Random search",            color="#8c8c8c", ls="--"),
    "hill_climbing": dict(label="Hill climbing (restarts)", color="#2b2b2b", ls="-."),
    "nn_2opt":       dict(label="NN + 2-opt",               color="#2b2b2b", ls="-."),
}
PROBLEM_TITLE = {"rastrigin": "Rastrigin", "rosenbrock": "Rosenbrock", "tsp": "TSP"}

plt.rcParams.update({
    "font.size": 9, "axes.edgecolor": "#b0b0b0", "axes.labelcolor": "#333333",
    "xtick.color": "#555555", "ytick.color": "#555555", "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": "#e6e6e6",
    "grid.linewidth": 0.6, "legend.frameon": False, "figure.dpi": 150,
})


def read_traces(folder):
    """{(problem, size): {method: {(instance, seed): (evaluations, best)}}}"""
    data = defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: ([], []))))
    paths = sorted(folder.glob("*_trace.csv"))
    if not paths:
        raise SystemExit(f"no *_trace.csv files in {folder}/ - run code/run_all.py first")
    for path in paths:
        with path.open(newline="") as file:
            for row in csv.DictReader(file):
                evaluations, best = data[(row["problem"], int(row["size"]))][row["method"]][
                    (int(row["instance_seed"]), int(row["seed"]))]
                evaluations.append(int(row["evaluation"]))
                best.append(float(row["best"]))
    return data


def curves(runs, best_known=None):
    """Matrix (runs x points) of best-so-far, divided by the instance's best if given."""
    evaluations = np.array(next(iter(runs.values()))[0])
    matrix = []
    for (instance, _seed), (evals, best) in sorted(runs.items()):
        if len(evals) != len(evaluations):
            raise ValueError("runs in one group were logged at different evaluations")
        best = np.array(best)
        matrix.append(best / best_known[instance] if best_known else best)
    return evaluations, np.array(matrix)


def tsp_best_known(methods):
    best = defaultdict(lambda: np.inf)
    for runs in methods.values():
        for (instance, _seed), (_evals, values) in runs.items():
            best[instance] = min(best[instance], values[-1])
    return best


def ordered(methods):
    return [m for m in STYLE if m in methods] + sorted(m for m in methods if m not in STYLE)


def style(method):
    s = STYLE.get(method, dict(label=method, color="#7a3fc9", ls="-"))
    return s["label"], s["color"], s["ls"]


def legend_on_top(fig, axes):
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=len(labels), bbox_to_anchor=(0.5, 0.94))


def convergence(problem, data, out):
    sizes = sorted(size for (p, size) in data if p == problem)
    if not sizes:
        return None
    fig, axes = plt.subplots(1, len(sizes), figsize=(3.4 * len(sizes), 3.4), squeeze=False)
    axes = axes[0]
    for ax, size in zip(axes, sizes):
        methods = data[(problem, size)]
        known = tsp_best_known(methods) if problem == "tsp" else None
        for method in ordered(methods):
            evaluations, matrix = curves(methods[method], known)
            if problem != "tsp":
                matrix = np.maximum(matrix, 1e-12)              # log scale needs > 0
            q1, median, q3 = np.percentile(matrix, [25, 50, 75], axis=0)
            label, color, ls = style(method)
            ax.fill_between(evaluations, q1, q3, color=color, alpha=0.15, linewidth=0)
            ax.plot(evaluations, median, color=color, ls=ls, lw=1.6, label=label)
        ax.set_title(f"{'n' if problem == 'tsp' else 'D'} = {size}  "
                     f"(budget {evaluations[-1]:,} evals, {matrix.shape[0]} runs)", fontsize=9)
        ax.set_xlabel("Objective evaluations")
        if problem == "tsp":
            ax.set_ylim(bottom=1.0)
        else:
            ax.set_yscale("log")
    axes[0].set_ylabel("Tour length / best found" if problem == "tsp" else "Best-so-far f(x)")
    fig.suptitle(f"{PROBLEM_TITLE.get(problem, problem)}: convergence "
                 "(line = median, band = IQR across runs)", y=0.99, fontsize=10)
    legend_on_top(fig, axes)
    fig.tight_layout(rect=(0, 0, 1, 0.88))
    path = out / f"convergence_{problem}.png"
    fig.savefig(path)
    plt.close(fig)
    return path


def scaling(data, out):
    problems = [p for p in ("rastrigin", "rosenbrock", "tsp") if any(k[0] == p for k in data)]
    fig, axes = plt.subplots(1, len(problems), figsize=(3.6 * len(problems), 3.4), squeeze=False)
    axes = axes[0]
    for ax, problem in zip(axes, problems):
        sizes = sorted(size for (p, size) in data if p == problem)
        methods = ordered({m for s in sizes for m in data[(problem, s)]})
        for k, method in enumerate(methods):
            xs, med, lo, hi = [], [], [], []
            for size in sizes:
                runs = data[(problem, size)].get(method)
                if not runs:
                    continue
                known = tsp_best_known(data[(problem, size)]) if problem == "tsp" else None
                finals = curves(runs, known)[1][:, -1]
                if problem == "tsp":
                    finals = 100 * (finals - 1)                 # gap in percent
                q1, m, q3 = np.percentile(finals, [25, 50, 75])
                xs.append(size), med.append(m), lo.append(m - q1), hi.append(q3 - m)
            label, color, ls = style(method)
            offset = 1 + 0.025 * (k - len(methods) / 2)        # keep error bars apart
            ax.errorbar(np.array(xs) * offset, med, yerr=[lo, hi], color=color, ls=ls, lw=1.6,
                        marker="o", ms=4, capsize=2, label=label)
        ax.set_title(PROBLEM_TITLE.get(problem, problem), fontsize=9)
        ax.set_xlabel("Cities" if problem == "tsp" else "Dimension")
        ax.set_xticks(sizes)
        if problem == "tsp":
            ax.set_ylabel("Final gap to best found (%)")
        else:
            ax.set_yscale("log")
            ax.set_ylabel("Final best f(x)")
    fig.suptitle("Scaling: final value against problem size (median, bars = IQR)",
                 y=0.99, fontsize=10)
    handles = {}
    for ax in axes:
        for h, l in zip(*ax.get_legend_handles_labels()):
            handles.setdefault(l, h)
    fig.legend(handles.values(), handles.keys(), loc="upper center", ncol=len(handles),
               bbox_to_anchor=(0.5, 0.94))
    fig.tight_layout(rect=(0, 0, 1, 0.88))
    path = out / "scaling.png"
    fig.savefig(path)
    plt.close(fig)
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--results", type=Path, default=Path("results"))
    parser.add_argument("--fig", type=Path, default=Path("fig"))
    args = parser.parse_args()
    args.fig.mkdir(parents=True, exist_ok=True)
    data = read_traces(args.results)
    paths = [convergence(p, data, args.fig) for p in ("rastrigin", "rosenbrock", "tsp")]
    paths.append(scaling(data, args.fig))
    for path in filter(None, paths):
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
