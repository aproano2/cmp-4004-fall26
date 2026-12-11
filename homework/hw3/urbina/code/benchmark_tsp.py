"""Benchmark TSP: ACO, SA, rutas aleatorias y KNN + 2-opt.
La ablación `aco_no_pheromone` (α = 0) se guarda en los mismos CSV, pero no
entra al Duel Scorecard: solo sirve para la discusión sobre las metáforas.
"""
import csv
import numpy as np
from benchmark_continuous import MAX_EVALS, RESULTS, SEEDS
from sa import sa_tsp
from tsp import aco, aco_no_pheromone, make_budget, make_instance, nn_2opt, random_tours

SIZES = [20, 30, 50]

def sa(budget, D, rng):
    return sa_tsp(budget, len(D), rng=rng)

METHODS = [aco, sa, random_tours, nn_2opt]
ABLATIONS = [aco_no_pheromone]

def run_case(method, D, seed, stats=None):
    budget = make_budget(D, MAX_EVALS)
    rng = np.random.default_rng(seed)
    if stats is not None:
        method(budget, D, rng=rng, stats=stats)
    else:
        method(budget, D, rng=rng)
    assert budget.used == len(budget.trace) == MAX_EVALS, method.__name__
    return budget

def main():
    RESULTS.mkdir(exist_ok=True)
    columns = ["problem", "n_cities", "method", "seed", "evaluations"]
    with (
        (RESULTS / "tsp_runs.csv").open("w", newline="", encoding="utf-8") as rf,
        (RESULTS / "tsp_traces.csv").open("w", newline="", encoding="utf-8") as tf,
        (RESULTS / "tsp_aco_edges.csv").open("w", newline="", encoding="utf-8") as ef,
    ):
        runs, traces, edges = csv.writer(rf), csv.writer(tf), csv.writer(ef)
        runs.writerow(columns + ["best_cost"])
        traces.writerow(columns + [f"eval_{i}" for i in range(1, MAX_EVALS + 1)])
        edges.writerow(["n_cities", "method", "seed", "iteration", "distinct_edges"])

        for n in SIZES:
            _, D = make_instance(n)
            for method in METHODS + ABLATIONS:
                for seed in SEEDS:
                    is_aco = method in (aco, aco_no_pheromone)
                    stats = {} if is_aco else None
                    budget = run_case(method, D, seed, stats)
                    row = ["tsp", n, method.__name__, seed, budget.used]
                    runs.writerow(row + [budget.best])
                    traces.writerow(row + budget.trace)
                    if is_aco:
                        for it, e in enumerate(stats["distinct_edges"]):
                            edges.writerow([n, method.__name__, seed, it, e])
                print(f"TSP {n} {method.__name__} listo", flush=True)

if __name__ == "__main__":
    main()
