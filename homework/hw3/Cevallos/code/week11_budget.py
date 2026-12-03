"""Budget from the CMP-4004 Week 11 studio, studios/week-11/swarm.py."""


class BudgetExhausted(Exception):
    pass


class Budget:
    """Every algorithm gets exactly the same number of fitness evaluations."""

    def __init__(self, f, max_evals):
        self.f, self.max_evals, self.used = f, max_evals, 0
        self.best = float("inf")
        self.trace = []          # best-so-far, indexed by EVALUATION

    def __call__(self, x):
        if self.used >= self.max_evals:
            raise BudgetExhausted()
        self.used += 1
        v = self.f(x)
        self.best = min(self.best, v)
        self.trace.append(self.best)
        return v

    def exhausted(self):
        return self.used >= self.max_evals
