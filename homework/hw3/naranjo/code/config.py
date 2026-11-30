"""Shared experimental protocol for HW3. Change values here only by team agreement."""

EVALS_PER_VARIABLE = 1000
CONTINUOUS_PROBLEMS = ("rastrigin", "rosenbrock")
CONTINUOUS_DIMS = (2, 10, 30)
TSP_SIZES = (20, 30, 50, 100)

SEEDS = range(0, 10)               # reported results
TUNING_SEEDS = range(100, 105)     # hyperparameter study and LLM arm
TSP_INSTANCE_SEEDS = range(1000, 1010)

LOG_POINTS = 200                   # best-so-far points saved per run

HILL_CLIMB_STEP = 0.1              # fraction of the variable range
HILL_CLIMB_PATIENCE = 100          # non-improving steps before restart


def budget_for(size):
    """Evaluation cap for a problem with `size` decision variables or cities."""
    return EVALS_PER_VARIABLE * size


def log_every(budget):
    return max(1, budget // LOG_POINTS)