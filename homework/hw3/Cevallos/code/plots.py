"""All figures. Run after the experiments."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

from analyze import FLOOR, load  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RES, FIG = ROOT / "results", ROOT / "fig"
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
# colour follows the algorithm; markers and line styles are a second channel
STYLE = {
    "RandomSearch": ("#8a8a8a", ":", None),
    "HillClimb-R": (INK, "--", None),
    "NN+2opt": (INK, "--", None),
    "GA": ("#257de0", "-", "o"),
    "SA": ("#00b894", "-", "s"),
    "PSO": ("#f2a600", "-", "^"),
    "ACO": ("#ec4647", "-", "D"),
    "ABC": ("#008a17", "-", "v"),
}
NAMES = {"rastrigin": "Rastrigin (shifted)", "rosenbrock": "Rosenbrock",
         "rastrigin_rot": "Rastrigin (rotated)"}
plt.rcParams.update({
    "font.size": 9, "axes.edgecolor": "#bbbbbb", "axes.labelcolor": INK,
    "text.color": INK, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.6, "legend.frameon": False,
    "savefig.dpi": 200, "savefig.bbox": "tight"})


def band(ax, tr, algo, style=None, label=None):
    color, ls, marker = style or STYLE[algo]
    g = tr[tr.algorithm == algo].groupby("evals").value
    med, lo, hi = g.median(), g.quantile(.25), g.quantile(.75)
    ax.plot(med.index, med, color=color, ls=ls, lw=1.8, marker=marker, ms=5,
            markevery=(0.1, 0.18), mec="white", mew=0.8, label=label or algo)
    ax.fill_between(med.index, lo, hi, color=color, alpha=0.13, lw=0)


def legend(fig, ax, ncol=6):
    h, l = ax.get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=ncol, bbox_to_anchor=(0.5, 1.0))


def convergence_continuous():
    tr = pd.read_csv(RES / "continuous_traces.csv")
    tr["value"] = tr.best_f.clip(lower=FLOOR)
    fig, axes = plt.subplots(2, 3, figsize=(11, 6.4))
    for r, f in enumerate(["rastrigin", "rosenbrock"]):
        for c, d in enumerate([2, 10, 30]):
            ax, t = axes[r, c], tr[(tr.problem == f) & (tr.dim == d)]
            for a in ["RandomSearch", "HillClimb-R", "GA", "SA", "PSO", "ABC"]:
                band(ax, t, a)
            ax.set(xscale="log", yscale="log", xlim=(10, t.evals.max()),
                   title=f"{NAMES[f]}, D={d}  (cap {t.evals.max():,})")
            if r == 1:
                ax.set_xlabel("objective evaluations")
            if c == 0:
                ax.set_ylabel("best-so-far error f − f*")
    legend(fig, axes[0, 0])
    fig.suptitle("Median and interquartile range over 20 seeds (floor 1e-12)",
                 y=0.005, fontsize=8, color=MUTED)
    fig.tight_layout(rect=(0, 0.01, 1, 0.95))
    fig.savefig(FIG / "convergence_continuous.png")


def tsp_traces():
    tr = pd.read_csv(RES / "tsp_traces.csv")
    opt = pd.read_csv(RES / "tsp_instances.csv").set_index("n").optimum
    tr["value"] = np.maximum(0, 100 * (tr.best_f / tr.dim.map(opt) - 1))
    return tr


def tsp_figure(algos, styles, filename, note):
    tr = tsp_traces()
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.7), sharey=True)
    for ax, n in zip(axes, [20, 30, 50]):
        t = tr[tr.dim == n]
        for a in algos:
            band(ax, t, a, styles.get(a))
        ax.set_yscale("symlog", linthresh=1)
        ax.set_yticks([0, 1, 3, 10, 30, 100, 300],
                      ["0", "1", "3", "10", "30", "100", "300"])
        ax.set(xscale="log", xlim=(10, t.evals.max()), ylim=(-0.15, 450),
               xlabel="objective evaluations",
               title=f"TSP, {n} cities  (cap {t.evals.max():,})")
    axes[0].set_ylabel("gap to proven optimum (%)")
    legend(fig, axes[0])
    fig.suptitle(note, y=0.005, fontsize=8, color=MUTED)
    fig.tight_layout(rect=(0, 0.02, 1, 0.91))
    fig.savefig(FIG / filename)


def heatmap():
    h = load("hparam_pso")
    med = h.groupby(["problem", "swarm", "w", "c1"]).metric.median()
    cmap = LinearSegmentedColormap.from_list(
        "blue", ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"])
    fig, axes = plt.subplots(2, 3, figsize=(11, 6.6), layout="constrained")
    for r, f in enumerate(["rastrigin", "rosenbrock"]):
        logs = np.log10(med.loc[f])
        vmin, vmax = logs.min(), logs.max()
        for c, n in enumerate([20, 40, 80]):
            ax = axes[r, c]
            M = med.loc[f].loc[n].unstack("c1")
            Z = np.log10(M.to_numpy())
            im = ax.imshow(Z, cmap=cmap, vmin=vmin, vmax=vmax, aspect="auto")
            for i in range(Z.shape[0]):
                for j in range(Z.shape[1]):
                    v = M.iat[i, j]
                    txt = f"{v:.1e}" if (v < 0.1 or v >= 1000) else f"{v:.3g}"
                    dark = (Z[i, j] - vmin) / (vmax - vmin) > 0.45
                    ax.text(j, i, txt, ha="center", va="center", fontsize=7.5,
                            color="white" if dark else INK)
            ax.set_xticks(range(len(M.columns)), [f"{v:g}" for v in M.columns.round(3)])
            ax.set_yticks(range(len(M.index)), [f"{v:g}" for v in M.index])
            ax.grid(False)
            ax.set_title(f"{NAMES[f]} D=10, swarm {n}")
            if r == 1:
                ax.set_xlabel("c1 = c2")
            if c == 0:
                ax.set_ylabel("inertia w")
        fig.colorbar(im, ax=axes[r, :], label="log10 median error (darker = worse)",
                     fraction=0.025, pad=0.01)
    fig.suptitle("PSO grid: median final error, 5 seeds per cell, 50,000 evaluations",
                 fontsize=10)
    fig.savefig(FIG / "hparam_pso_heatmap.png")


def separability():
    df = load("continuous")
    order = ["ABC", "PSO", "SA", "GA", "HillClimb-R", "RandomSearch"]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
    for ax, d in zip(axes, [10, 30]):
        for k, (f, label, color, marker, off) in enumerate([
                ("rastrigin", "separable", "#257de0", "o", -0.12),
                ("rastrigin_rot", "rotated (non-separable)", "#f47230", "D", 0.12)]):
            g = df[(df.problem == f) & (df.dim == d)].groupby("algorithm").metric
            med = g.median().loc[order]
            err = np.abs(np.vstack([g.quantile(.25).loc[order] - med,
                                    g.quantile(.75).loc[order] - med]))
            ax.errorbar(med, np.arange(len(order)) + off, xerr=err, fmt=marker,
                        color=color, ms=6, mec="white", lw=1.5, label=label)
        ax.set(xscale="log", title=f"Rastrigin, D={d}",
               xlabel="final error (median, IQR; log scale)")
        ax.set_yticks(range(len(order)), order)
    axes[0].invert_yaxis()
    legend(fig, axes[0], 2)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    fig.savefig(FIG / "separability_rastrigin.png")


if __name__ == "__main__":
    FIG.mkdir(exist_ok=True)
    convergence_continuous()
    tsp_figure(["RandomSearch", "NN+2opt", "GA", "SA", "ACO", "ABC"], {},
               "convergence_tsp.png", "Median and interquartile range over 20 seeds")
    tsp_figure(["RandomSearch", "ACO", "ACO-noPheromone", "ACO-noHeuristic"],
               {"ACO-noPheromone": ("#257de0", "-", "o"),
                "ACO-noHeuristic": ("#00b894", "-", "s")},
               "ablation_aco.png",
               "noPheromone: alpha = 0 (distance heuristic only); "
               "noHeuristic: beta = 0 (pheromone memory only). Median, IQR, 20 seeds")
    heatmap()
    separability()
