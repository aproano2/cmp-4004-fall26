import unittest

import numpy as np

from baselines import (hill_climbing, nearest_neighbour_tour, nn_two_opt, tour_to_keys,
                       tsp_distances)
from optimization import Budget, make_problem


def tour_length(distances, tour):
    return float(distances[tour, np.roll(tour, -1)].sum())


class BaselineTests(unittest.TestCase):
    def test_distances_match_the_problem_objective(self):
        for n, seed in [(5, 42), (20, 1000), (30, 1007)]:
            problem = make_problem("tsp", n, seed)
            distances = tsp_distances(n, seed)
            tour = np.random.default_rng(0).permutation(n)
            self.assertAlmostEqual(problem.objective(tour_to_keys(tour)),
                                   tour_length(distances, tour))

    def test_nearest_neighbour_visits_every_city_once(self):
        tour = nearest_neighbour_tour(tsp_distances(25, 3), start=7)
        self.assertEqual(tour[0], 7)
        self.assertEqual(sorted(tour), list(range(25)))

    def test_hill_climbing_spends_exact_budget_and_is_reproducible(self):
        for name in ("rastrigin", "rosenbrock"):
            for evaluations in (1, 7, 500):
                with self.subTest(problem=name, budget=evaluations):
                    problem = make_problem(name, 5)
                    traces = []
                    for _ in range(2):
                        budget = Budget(problem.objective, evaluations)
                        hill_climbing(budget, 5, problem.bounds, np.random.default_rng(1))
                        self.assertEqual(budget.used, evaluations)
                        traces.append(budget.trace)
                    self.assertEqual(traces[0], traces[1])

    def test_hill_climbing_restarts_after_patience_failures(self):
        # A flat objective never improves, so every (patience + 1)-th point is a restart.
        points = []
        budget = Budget(lambda x: points.append(np.copy(x)) or 1.0, 30)
        hill_climbing(budget, 3, (-5.0, 5.0), np.random.default_rng(0), step=1e-6, patience=4)
        for start in range(0, 30, 5):
            for k in range(start + 1, start + 5):
                self.assertLess(np.abs(points[k] - points[start]).max(), 1e-3)   # local step
            if start:
                self.assertGreater(np.abs(points[start] - points[start - 5]).max(), 1e-3)  # restart

    def test_nn_two_opt_spends_exact_budget_and_beats_nn(self):
        for n, evaluations in [(8, 1), (8, 50), (20, 3000)]:
            with self.subTest(cities=n, budget=evaluations):
                problem = make_problem("tsp", n, 1000)
                distances = tsp_distances(n, 1000)
                budget = Budget(problem.objective, evaluations)
                nn_two_opt(budget, distances, np.random.default_rng(0))
                self.assertEqual(budget.used, evaluations)
                first_nn = tour_length(distances, nearest_neighbour_tour(
                    distances, int(np.random.default_rng(0).permutation(n)[0])))
                self.assertLessEqual(budget.best, first_nn + 1e-9)

    def test_nn_two_opt_survives_exhausting_all_start_cities(self):
        problem = make_problem("tsp", 5, 1000)
        budget = Budget(problem.objective, 2000)    # far more than 5 restarts need
        nn_two_opt(budget, tsp_distances(5, 1000), np.random.default_rng(0))
        self.assertEqual(budget.used, 2000)


if __name__ == "__main__":
    unittest.main()
