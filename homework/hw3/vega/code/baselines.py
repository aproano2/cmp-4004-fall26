"""Problem-specific baselines for HW3. Both spend exactly the Budget cap.

hill_climbing -- continuous problems. Each step perturbs ONE random coordinate
                 with a Gaussian (sigma = step x range), accepts only strict
                 improvements, and restarts from a uniform random point after
                 `patience` consecutive failures. One-coordinate moves were chosen
                 because perturbing all coordinates at once with the same sigma
                 left the baseline barely better than random search in 10D/30D
                 (e.g. Rastrigin 30D median 305 vs 4 with one-coordinate moves),
                 which would not give the baseline a fair shot.
nn_two_opt    -- TSP. Nearest-neighbour tour, then first-improvement 2-opt.
                 Every candidate tour is scored through the Budget (one 2-opt
                 move = one objective evaluation). At a 2-opt local optimum the
                 search restarts from the NN tour of another start city; once
                 every start city has been used, it restarts from random tours.

Note for the report: the NN construction reads the distance matrix directly and
does not spend evaluations. The metaheuristics only see tour lengths. This is
the information advantage a problem-specific heuristic is supposed to have, but
it must be stated in "Where we may have been unfair".
"""
import numpy as np

from config import HILL_CLIMB_PATIENCE, HILL_CLIMB_STEP
from optimization import BudgetExhausted


def hill_climbing(budget, dim, bounds, rng, step=HILL_CLIMB_STEP, patience=HILL_CLIMB_PATIENCE):
    if step <= 0 or patience < 1:
        raise ValueError("step must be positive and patience at least 1")
    lo, hi = bounds
    sigma = step * (hi - lo)
    try:
        while True:                                   # one iteration = one restart
            x = rng.uniform(lo, hi, dim)
            score = budget(x)
            failures = 0
            while failures < patience:
                candidate = x.copy()
                j = rng.integers(dim)
                candidate[j] = np.clip(candidate[j] + rng.normal(0, sigma), lo, hi)
                candidate_score = budget(candidate)
                if candidate_score < score:
                    x, score, failures = candidate, candidate_score, 0
                else:
                    failures += 1
    except BudgetExhausted:
        pass


def tsp_distances(n_cities, instance_seed):
    """Distance matrix of the TSP instance built by optimization.make_problem.

    Must generate points exactly like make_problem; test_baselines checks this.
    """
    points = np.random.default_rng(instance_seed).uniform(0, 1, (n_cities, 2))
    return np.linalg.norm(points[:, None] - points[None, :], axis=2)


def tour_to_keys(tour):
    """Random-key vector whose argsort is `tour`, so the Budget can score it."""
    keys = np.empty(len(tour))
    keys[tour] = np.arange(len(tour)) / len(tour)
    return keys


def nearest_neighbour_tour(distances, start):
    n = len(distances)
    unvisited = np.ones(n, dtype=bool)
    unvisited[start] = False
    tour = [start]
    for _ in range(n - 1):
        nxt = int(np.argmin(np.where(unvisited, distances[tour[-1]], np.inf)))
        tour.append(nxt)
        unvisited[nxt] = False
    return np.array(tour)


def nn_two_opt(budget, distances, rng):
    n = len(distances)
    if n < 4:
        raise ValueError("2-opt needs at least 4 cities")
    starts = rng.permutation(n)
    restart = 0
    try:
        while True:
            if restart < n:
                tour = nearest_neighbour_tour(distances, int(starts[restart]))
            else:
                tour = rng.permutation(n)
            restart += 1
            score = budget(tour_to_keys(tour))
            improved = True
            while improved:                           # first-improvement 2-opt
                improved = False
                for i in range(n - 1):
                    # i = 0, j = n - 1 would just reverse the whole tour.
                    for j in range(i + 2, n if i > 0 else n - 1):
                        candidate = tour.copy()
                        candidate[i + 1:j + 1] = candidate[i + 1:j + 1][::-1]
                        candidate_score = budget(tour_to_keys(candidate))
                        if candidate_score < score - 1e-12:
                            tour, score, improved = candidate, candidate_score, True
    except BudgetExhausted:
        pass
