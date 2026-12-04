"""Benchmark problems. Instances are fixed (seeded) and shared by all algorithms."""
import numpy as np

INSTANCE_SEED = 2026


class Continuous:
    """Rastrigin (optimum randomly shifted), rotated+shifted Rastrigin
    (separability diagnostic) and Rosenbrock. Global minimum value is 0."""

    BOUNDS = {"rastrigin": (-5.12, 5.12), "rastrigin_rot": (-5.12, 5.12),
              "rosenbrock": (-5.0, 10.0)}

    def __init__(self, name, dim):
        self.name, self.dim = name, dim
        self.lb, self.ub = self.BOUNDS[name]
        rng = np.random.default_rng([INSTANCE_SEED, dim])
        # Shift so that centre-biased operators get no free advantage.
        self.shift = rng.uniform(-2.5, 2.5, dim)
        q, r = np.linalg.qr(rng.standard_normal((dim, dim)))
        self.rot = q * np.sign(np.diag(r))
        self.optimum = (np.ones(dim) if name == "rosenbrock" else self.shift.copy())

    def evaluate_batch(self, X):
        X = np.atleast_2d(X)
        if self.name == "rosenbrock":
            a = X[:, 1:] - X[:, :-1] ** 2
            b = 1.0 - X[:, :-1]
            return (100.0 * a * a + b * b).sum(axis=1)
        Z = X - self.shift
        if self.name == "rastrigin_rot":
            Z = Z @ self.rot.T
        return 10.0 * self.dim + (Z * Z - 10.0 * np.cos(2 * np.pi * Z)).sum(axis=1)

    def evaluate(self, x):
        if self.name == "rosenbrock":
            a = x[1:] - x[:-1] ** 2
            b = 1.0 - x[:-1]
            return 100.0 * a.dot(a) + b.dot(b)
        z = x - self.shift
        if self.name == "rastrigin_rot":
            z = self.rot @ z
        return 10.0 * self.dim + z.dot(z) - 10.0 * np.cos(2 * np.pi * z).sum()


class TSP:
    """Symmetric Euclidean TSP, cities uniform in the unit square."""

    def __init__(self, n, instance=0):
        self.name, self.n, self.dim = "tsp", n, n
        key = [INSTANCE_SEED, n] + ([instance] if instance else [])
        self.coords = np.random.default_rng(key).random((n, 2))
        diff = self.coords[:, None, :] - self.coords[None, :, :]
        self.D = np.sqrt((diff ** 2).sum(-1))
        self.Dl = self.D.tolist()  # much faster for scalar look-ups

    def evaluate(self, tour):
        D = self.Dl
        total, prev = 0.0, tour[-1]
        for c in tour:
            total += D[prev][c]
            prev = c
        return total

    def evaluate_batch(self, T):
        T = np.asarray(T)
        return self.D[T, np.roll(T, -1, axis=1)].sum(axis=1)

    def reversal_delta(self, t, i, j):
        D = self.Dl
        a, b, c, d = t[i - 1], t[i], t[j], t[(j + 1) % self.n]
        return D[a][c] + D[b][d] - D[a][b] - D[c][d]
