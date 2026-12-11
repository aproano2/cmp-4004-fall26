"""Convergencia TSP: mediana y banda P25-P75 entre 10 semillas, eje x = evaluaciones."""
import csv
import matplotlib.pyplot as plt
import numpy as np
from benchmark_tsp import RESULTS, SIZES

FIG = RESULTS.parent / "fig"

# Color fijo por método (no por ranking), para que coincida en los tres paneles.
STYLE = {
    "aco":              ("ACO", "#257de0", "-"),
    "sa":               ("SA (desde cero)", "#f47230", "-"),
    "nn_2opt":          ("Vecino más cercano + 2-opt", "#00b894", "-"),
    "random_tours":     ("Rutas aleatorias", "#f2a600", "-"),
    "aco_no_pheromone": ("ACO sin feromona (ablación α=0)", "#7a7a7a", "--"),
}

def main():
    groups = {}
    with open(RESULTS / "tsp_traces.csv", newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader)
        evals = np.arange(1, len(header) - 5 + 1)
        for row in reader:
            groups.setdefault((int(row[1]), row[2]), []).append(np.array(row[5:], float))

    FIG.mkdir(exist_ok=True)
    fig, axes = plt.subplots(1, len(SIZES), figsize=(14, 4.4))
    for n, ax in zip(SIZES, axes):
        for method, (label, color, ls) in STYLE.items():
            traces = np.array(groups[(n, method)])
            q25, med, q75 = np.percentile(traces, [25, 50, 75], axis=0)
            ax.plot(evals, med, color=color, ls=ls, lw=2, label=label)
            ax.fill_between(evals, q25, q75, color=color, alpha=0.18, lw=0)
        ax.set_yscale("log")
        ax.set_title(f"{n} ciudades")
        ax.set_xlabel("Evaluaciones (rutas completas evaluadas)")
        ax.grid(alpha=0.25)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    axes[0].set_ylabel("Mejor longitud acumulada (log)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=5, fontsize=9, frameon=False)
    fig.suptitle("TSP — mediana y banda P25–P75 entre 10 semillas, presupuesto 10.000 evaluaciones")
    plt.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(FIG / "tsp_convergence.png", dpi=180)
    plt.close(fig)

if __name__ == "__main__":
    main()
