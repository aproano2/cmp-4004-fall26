import numpy as np

from baselines import hill_climbing, random_search
from sa import sa_continuous
from swarm import Budget, pso, rastrigin

METHODS = [pso, sa_continuous, random_search, hill_climbing]


def run_case(method, objective, dim, bounds, max_evals, seed):
    budget = Budget(objective, max_evals)
    # cada método arranca con la misma semilla
    method(budget, dim=dim, bounds=bounds, rng=np.random.default_rng(seed))
    assert budget.used == len(budget.trace) == max_evals, method.__name__
    return budget


if __name__ == "__main__":
    for method in METHODS:
        budget = run_case(method, rastrigin, 2, (-5.12, 5.12), 120, 42)
        print(f"{method.__name__:15} {budget.used} {len(budget.trace)} {budget.best:.6f}")