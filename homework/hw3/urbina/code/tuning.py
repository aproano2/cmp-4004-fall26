from time import perf_counter

import numpy as np

from benchmark_continuous import BOUNDS, MAX_EVALS
from swarm import SEED, Budget, pso, rastrigin

DIM = 10
TUNE_SEEDS = list(range(SEED + 100, SEED + 105))
TEST_SEEDS = list(range(SEED + 200, SEED + 210))
CHECKPOINTS = [100, 1000, 3000, 6000, MAX_EVALS]


def run_pso(n, c, seed):
    budget = Budget(rastrigin, MAX_EVALS)
    pso(budget, dim=DIM, bounds=BOUNDS, n=n, c1=c, c2=c, rng=np.random.default_rng(seed))
    assert budget.used == len(budget.trace) == MAX_EVALS
    return budget


def evaluate(n, c, seeds):
    rows = []
    for seed in seeds:
        start = perf_counter()
        b = run_pso(n, c, seed)
        elapsed = perf_counter() - start
        rows.append([seed, b.used, elapsed, *[b.trace[k - 1] for k in CHECKPOINTS]])
    med = np.median([row[3:] for row in rows], axis=0)
    return rows, med

