"""Sanity checks for the protocol. Run:  python test_core.py"""
import itertools
import numpy as np
import algos_continuous as AC
import algos_tsp as AT
import tsp_exact
from budget import Budget, BudgetExhausted
from problems import TSP, Continuous


class Audit:
    """Independent counter placed around a problem's full evaluations."""

    def __init__(self, p):
        self.p, self.count = p, 0

    def __getattr__(self, a):
        return getattr(self.p, a)

    def evaluate(self, x):
        self.count += 1
        return self.p.evaluate(x)

    def evaluate_batch(self, X):
        self.count += len(X)
        return self.p.evaluate_batch(X)

    def reversal_delta(self, t, i, j):
        self.count += 1
        return self.p.reversal_delta(t, i, j)


def run(fn, problem, cap, seed):
    b = Budget(problem, cap)
    try:
        fn(b, np.random.default_rng(seed))
    except BudgetExhausted:
        return b
    raise AssertionError("optimiser returned before using its budget")


def test_functions():
    for name in ("rastrigin", "rastrigin_rot", "rosenbrock"):
        for d in (2, 10, 30):
            p = Continuous(name, d)
            assert abs(p.evaluate(p.optimum)) < 1e-9
            X = np.random.default_rng(0).uniform(p.lb, p.ub, (20, d))
            assert np.allclose(p.evaluate_batch(X), [p.evaluate(x) for x in X])


def test_reversal_delta():
    p, rng = TSP(20), np.random.default_rng(0)
    tour = rng.permutation(20).tolist()
    for i, j in itertools.islice(AT.move_stream(rng, 20), 500):
        new = tour[:]
        AT.reverse(new, i, j)
        assert abs(p.evaluate(tour) + p.reversal_delta(tour, i, j) - p.evaluate(new)) < 1e-9
        tour = new


def test_order_crossover():
    rng = np.random.default_rng(1)
    for _ in range(500):
        a, b = rng.permutation(12).tolist(), rng.permutation(12).tolist()
        i, j = sorted(rng.choice(12, 2, replace=False).tolist())
        c = AT.order_crossover(a, b, i, j)
        assert sorted(c) == list(range(12)) and c[i:j + 1] == a[i:j + 1]


def test_budget_exact_and_deterministic():
    cases = [({**AC.ALGORITHMS, **AC.POSTHOC}, Continuous("rastrigin", 10)),
             (AT.ALGORITHMS, TSP(30))]
    for algos, base in cases:
        for name, fn in algos.items():
            for cap in (101, 3217):  # caps that split generations midway
                a = Audit(base)
                b = run(fn, a, cap, 7)
                assert b.used == cap == a.count, (name, cap, b.used, a.count)
                assert abs(base.evaluate(b.best_x) - b.best_f) < 1e-8, name
                if base.name == "tsp":
                    assert sorted(b.best_x) == list(range(base.n)), name
                else:
                    assert np.all((b.best_x >= base.lb) & (b.best_x <= base.ub)), name
                vals = [v for _, v in b.events]
                assert vals == sorted(vals, reverse=True), name
            assert run(fn, base, 2000, 3).events == run(fn, base, 2000, 3).events, name


def test_sa_all_required_sizes():
    for name, fn, problem in [
        ("SA-cont", AC.ALGORITHMS["SA"], Continuous(f, d))
        for f in ("rastrigin", "rosenbrock") for d in (2, 10, 30)
    ] + [("SA-tsp", AT.ALGORITHMS["SA"], TSP(n)) for n in (20, 30, 50)]:
        for cap in (1, 100, 101, 102, 1000):
            audit = Audit(problem)
            b = run(fn, audit, cap, 11)
            assert b.used == audit.count == cap, name
            assert np.isclose(problem.evaluate(b.best_x), b.best_f), name


def test_exact_solver():
    p = TSP(8)
    brute = min(p.evaluate([0, *q]) for q in itertools.permutations(range(1, 8)))
    length, tour = tsp_exact.solve(p.D)
    assert abs(length - brute) < 1e-9 and sorted(tour) == list(range(8))


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            print("PASS", k)
