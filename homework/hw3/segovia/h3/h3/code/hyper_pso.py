import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from tuning import DIM, MAX_EVALS, TUNE_SEEDS, run_pso

N_VALUES = [10, 20, 30, 50, 80]
C_VALUES = [0.5, 1.0, 1.5, 2.0, 2.5]
H3 = Path(__file__).resolve().parent.parent
RESULTS = H3 / "results"
FIG = H3 / "fig"


def main():
    RESULTS.mkdir(exist_ok=True)
    FIG.mkdir(exist_ok=True)
    med = np.zeros((len(N_VALUES), len(C_VALUES)))
    with (RESULTS / "pso_hyper_runs.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["problem", "dim", "n_particles", "c1_c2", "seed", "evaluations", "best_cost"])
        for i, n in enumerate(N_VALUES):
            for j, c in enumerate(C_VALUES):
                finals = []
                for s in TUNE_SEEDS:
                    b = run_pso(n, c, s)
                    finals.append(b.best)
                    w.writerow(["rastrigin", DIM, n, c, s, b.used, b.best])
                med[i, j] = np.median(finals)
            print(f"n={n} listo", flush=True)

    print("\n| n \\ c1=c2 | " + " | ".join(str(c) for c in C_VALUES) + " |")
    print("|---|" + "---:|" * len(C_VALUES))
    for i, n in enumerate(N_VALUES):
        print(f"| {n} | " + " | ".join(f"{v:.1f}" for v in med[i]) + " |")

    fig, ax = plt.subplots(figsize=(6.4, 4.8))
    im = ax.imshow(med, cmap="Blues_r", aspect="auto")
    ax.set_xticks(range(len(C_VALUES)), [str(c) for c in C_VALUES])
    ax.set_yticks(range(len(N_VALUES)), [str(n) for n in N_VALUES])
    ax.set_xlabel("c1 = c2")
    ax.set_ylabel("Número de partículas (n)")
    thr = med.min() + (med.max() - med.min()) / 2
    for i in range(len(N_VALUES)):
        for j in range(len(C_VALUES)):
            ax.text(j, i, f"{med[i, j]:.1f}", ha="center", va="center", fontsize=9,
                    color="white" if med[i, j] < thr else "black")
    fig.colorbar(im, ax=ax, label="Costo final (mediana, 5 semillas)")
    ax.set_title(f"PSO en Rastrigin {DIM}D, {MAX_EVALS} evaluaciones")
    plt.tight_layout()
    fig.savefig(FIG / "pso_heatmap.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    main()
