import csv
import matplotlib.pyplot as plt
import numpy as np

from benchmark_continuous import DIMS, PROBLEMS, RESULTS
from run_continuous import METHODS

FIG = RESULTS.parent / "fig"


def main():
    groups = {}
    csv_path = RESULTS / "continuous_traces.csv"

    with open(csv_path, "r", newline="", encoding="utf-8") as file:
        reader = csv.reader(file)
        header = next(reader)
        num_evals = len(header) - 5
        evals = np.arange(1, num_evals + 1)

        for row in reader:
            problem = row[0]
            dim = int(row[1])
            method = row[2]
            costs = np.array(row[5:], dtype=float)

            key = (problem, dim, method)
            if key not in groups:
                groups[key] = []
            groups[key].append(costs)

    FIG.mkdir(exist_ok=True)
    method_names = [m.__name__ for m in METHODS]

    for objective in PROBLEMS:
        problem = objective.__name__
        fig, axes = plt.subplots(1, len(DIMS), figsize=(12, 4))

        for dim, ax in zip(DIMS, axes):
            for method in method_names:
                traces = np.array(groups[(problem, dim, method)])
                # calculamos mediana y cuartiles entre las 10 semillas
                q25, med, q75 = np.percentile(traces, [25, 50, 75], axis=0)

                p = ax.plot(evals, med, label=method.replace("_", " "))
                color = p[0].get_color()
                ax.fill_between(evals, q25, q75, color=color, alpha=0.18)

            # usamos symlog porque algunas corridas llegan a 0
            ax.set_yscale("symlog", linthresh=0.01)
            ax.set_title(f"{dim}D")
            ax.set_xlabel("Evaluaciones")
            ax.grid(alpha=0.25)

        axes[0].set_ylabel("Mejor costo acumulado")
        axes[0].legend(fontsize=8)
        fig.suptitle(problem.capitalize())
        plt.tight_layout()
        fig.savefig(FIG / f"{problem}_convergence.png", dpi=180)
        plt.close(fig)


if __name__ == "__main__":
    main()