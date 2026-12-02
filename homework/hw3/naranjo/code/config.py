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

# --- SA hyperparameter study and LLM-tuner arm (Part 2 study + Part 3, option B) ---
# Tuning never touches the reported seeds/instances: it uses TUNING_SEEDS and its
# own TSP instances; the chosen configuration is then re-run on SEEDS (and
# TSP_INSTANCE_SEEDS), the same runs as the main comparison.
TUNING_PROBLEMS = (("rastrigin", 10), ("rosenbrock", 10), ("tsp", 30))
TUNING_TSP_INSTANCE_SEEDS = range(2000, 2005)       # paired with TUNING_SEEDS

SA_TEMPERATURE_RANGE = (1e-3, 1e3)                  # initial temperature T0
SA_STEP_RANGE = (1e-3, 0.5)                         # Gaussian sigma / variable range
HPARAM_TEMPERATURES = (1e-3, 1e-2, 1e-1, 1.0, 10.0, 100.0, 1000.0)
HPARAM_STEPS = (0.001, 0.003, 0.01, 0.03, 0.1, 0.3)

TUNER_CONFIGS = 12                # configurations each tuner may evaluate
TUNER_GRID_SHAPE = (4, 3)         # temperature x step, cell-centred in log space
TUNER_REPEATS = 5                 # independent runs of the stochastic tuners
LLM_MODEL = "qwen2.5:3b"
LLM_TEMPERATURE = 0.7             # > 0 so the 5 repeats differ; seed = repeat
