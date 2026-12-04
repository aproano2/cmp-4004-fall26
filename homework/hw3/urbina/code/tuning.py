import numpy as np

from swarm import SEED, Budget, pso, rastrigin

DIM = 10
MAX_EVALS = 6000
TUNE_SEEDS = list(range(SEED, SEED + 5))
TEST_SEEDS = list(range(SEED + 5, SEED + 10))
N_RANGE = (10, 80)
C_RANGE = (0.5, 2.5)
CHECKPOINTS = [600, 1200, 2400, 4800, 6000]

_memo = {}


def clip_config(n, c):
    n = int(round(min(max(n, N_RANGE[0]), N_RANGE[1])))
    c = round(float(min(max(c, C_RANGE[0]), C_RANGE[1])), 2)
    return n, c


def run_pso(n, c, seed):
    budget = Budget(rastrigin, MAX_EVALS)
    pso(budget, dim=DIM, n=n, c1=c, c2=c, rng=np.random.default_rng(seed))
    assert budget.used == MAX_EVALS
    return budget


def evaluate(n, c, seeds=None):
    seeds = TUNE_SEEDS if seeds is None else seeds
    key = (n, c, tuple(seeds))
    if key not in _memo:
        runs = [run_pso(n, c, s) for s in seeds]
        finals = [b.best for b in runs]
        traces = np.array([b.trace for b in runs])
        med = np.median(traces, axis=0)
        _memo[key] = {
            "score": float(np.median(finals)),
            "finals": finals,
            "checkpoints": [float(med[k - 1]) for k in CHECKPOINTS],
        }
    return _memo[key]
