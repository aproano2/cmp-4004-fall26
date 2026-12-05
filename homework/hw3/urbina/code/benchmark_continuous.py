import csv
from pathlib import Path

from run_continuous import METHODS, run_case
from swarm import SEED, rastrigin, rosenbrock

PROBLEMS = [rastrigin, rosenbrock]
DIMS = [2, 10, 30]
SEEDS = range(SEED, SEED + 10)
BOUNDS = (-5.12, 5.12)
MAX_EVALS = 10_000
RESULTS = Path(__file__).resolve().parent.parent / "results"


def main():
    RESULTS.mkdir(exist_ok=True)
    columns = ["problem", "dim", "method", "seed", "evaluations"]
    trace_columns = [f"eval_{i}" for i in range(1, MAX_EVALS + 1)]
    with (
        (RESULTS / "continuous_runs.csv").open("w", newline="", encoding="utf-8") as runs_file,
        (RESULTS / "continuous_traces.csv").open("w", newline="", encoding="utf-8") as traces_file,
    ):
        runs = csv.writer(runs_file)
        traces = csv.writer(traces_file)
        runs.writerow(columns + ["best_cost"])
        traces.writerow(columns + trace_columns)

        for objective in PROBLEMS:
            for dim in DIMS:
                for method in METHODS:
                    for seed in SEEDS:
                        budget = run_case(method, objective, dim, BOUNDS, MAX_EVALS, seed)
                        row = [objective.__name__, dim, method.__name__, seed, budget.used]
                        runs.writerow(row + [budget.best])
                        # cada columna guarda el mejor costo hasta esa evaluación
                        traces.writerow(row + budget.trace)
                print(f"{objective.__name__} {dim}D listo", flush=True)

    total = len(PROBLEMS) * len(DIMS) * len(METHODS) * len(SEEDS)
    print(f"{total} corridas guardadas en {RESULTS}")


if __name__ == "__main__":
    main()