"""The experimental protocol, in one place."""
SEEDS = range(20)             # evaluation seeds (main comparison)
TUNING_SEEDS = range(1000, 1005)  # disjoint seeds for the hyperparameter grid
CONT_FUNCS = ["rastrigin", "rosenbrock", "rastrigin_rot"]  # last one: diagnostic
DIMS = [2, 10, 30]
TSP_SIZES = [20, 30, 50]
MAIN_TSP = ["RandomSearch", "NN+2opt", "GA", "SA", "ACO", "ABC"]
EXTRA_INSTANCES = range(1, 6)     # robustness check: 5 more instances per size
ROBUST_SEEDS = range(10)


def cont_cap(dim):
    return 5000 * dim         # 10 000 / 50 000 / 150 000 evaluations


def tsp_cap(n):
    return 2000 * n           # 40 000 / 60 000 / 100 000 evaluations


PSO_GRID = {"w": [0.4, 0.6, 0.729, 0.9, 1.0],
            "c": [0.5, 1.0, 1.49445, 2.0, 2.5],   # c1 = c2 = c
            "swarm": [20, 40, 80]}
GRID_DIM = 10
