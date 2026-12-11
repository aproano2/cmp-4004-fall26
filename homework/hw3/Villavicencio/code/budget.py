"""Evaluation-budget wrapper: the only door to the objective function.

Counting rule (identical for every algorithm): ONE evaluation each time an
algorithm learns the objective value of ONE candidate solution, whether it is
computed from scratch or incrementally (TSP segment-reversal delta).
"""
import numpy as np


from week11_budget import Budget as CourseBudget, BudgetExhausted


class Budget:
    def __init__(self, problem, max_evals):
        self.problem = problem
        self.counter = CourseBudget(float, int(max_evals))
        self.best_f = np.inf
        self.best_x = None
        self.events = []  # (evaluation index, new best value)

    @property
    def used(self):
        return self.counter.used

    @property
    def max_evals(self):
        return self.counter.max_evals

    @property
    def remaining(self):
        return self.max_evals - self.used

    def _check(self):
        if self.used >= self.max_evals:
            raise BudgetExhausted

    def _improve(self, x, f):
        self.best_f = float(f)
        self.best_x = x
        self.events.append((self.used, self.best_f))

    def __call__(self, x):
        """Full evaluation of one candidate."""
        self._check()
        f = self.counter(self.problem.evaluate(x))
        if f < self.best_f:
            self._improve(x.copy(), f)
        return f

    def batch(self, X):
        """Evaluate the rows of X in order. If the cap is reached midway, only
        the rows that fit are evaluated (and remembered), then it raises."""
        self._check()
        k = min(len(X), self.remaining)
        F = self.problem.evaluate_batch(X[:k])
        for i in range(k):
            self.counter(F[i])
            if F[i] < self.best_f:
                self._improve(X[i].copy(), F[i])
        if k < len(X):
            raise BudgetExhausted
        return F

    def reversal(self, tour, f_tour, i, j):
        """TSP only: value of `tour` with tour[i..j] reversed (1 <= i < j)."""
        self._check()
        f = self.counter(f_tour + self.problem.reversal_delta(tour, i, j))
        if f < self.best_f - 1e-12:
            cand = tour[:]
            cand[i:j + 1] = cand[i:j + 1][::-1]
            self._improve(cand, f)
        return f

    def trace(self, checkpoints):
        """Best-so-far value after each number of evaluations in `checkpoints`."""
        ev = np.array([e for e, _ in self.events])
        val = np.array([v for _, v in self.events])
        idx = np.searchsorted(ev, checkpoints, side="right") - 1
        return np.where(idx >= 0, val[np.maximum(idx, 0)], np.nan)
