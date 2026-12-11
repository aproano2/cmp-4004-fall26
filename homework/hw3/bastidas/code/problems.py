"""Problemas de prueba y el arnés de presupuesto (Budget).

`Budget` es el envoltorio de la semana 11 (studios/week-11/swarm.py), copiado
sin cambios de lógica: cada algoritmo recibe exactamente el mismo número de
evaluaciones de la función objetivo y la traza se indexa por EVALUACIÓN.

Regla de conteo que usamos en todo el deber (y que el reporte defiende):
    1 evaluación = puntuar UNA solución candidata completa con la función
    objetivo (un vector x en continuo, un tour completo en TSP).
Nadie usa evaluación incremental (delta) "gratis": el 2-opt de la línea base
también paga una evaluación por cada movimiento que prueba.
"""
import numpy as np

SEED = 20250806          # semilla del curso (notebook de la semana 11)


# =============================================================================
# Budget — copiado de studios/week-11/swarm.py
# =============================================================================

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

    def remaining(self):
        return self.max_evals - self.used


# =============================================================================
# Problemas continuos (mínimo global 0 en ambos)
# =============================================================================

def rastrigin(x):
    x = np.asarray(x, dtype=float)
    return float(10 * len(x) + np.sum(x**2 - 10 * np.cos(2 * np.pi * x)))


def rosenbrock(x):
    x = np.asarray(x, dtype=float)
    return float(np.sum(100 * (x[1:] - x[:-1]**2)**2 + (1 - x[:-1])**2))


def make_transformed(base, dim, shift=True, rotate=False, seed=SEED):
    """Ablación de estructura: f(Q·(x − s)). El desplazamiento s ~ U(−2, 2)^d saca el
    óptimo del centro de la caja; la rotación ortogonal Q (QR de una gaussiana)
    destruye la separabilidad. El mínimo sigue siendo 0, ahora en x = s."""
    rng = np.random.default_rng(seed + 7 * dim)
    s = rng.uniform(-2, 2, dim) if shift else np.zeros(dim)
    Q = np.linalg.qr(rng.normal(size=(dim, dim)))[0] if rotate else np.eye(dim)

    def f(x):
        return base(Q @ (np.asarray(x, dtype=float) - s))
    return f


CONTINUOUS = {
    # nombre: (función, cotas de la caja de búsqueda)
    "rastrigin": (rastrigin, (-5.12, 5.12)),
    "rosenbrock": (rosenbrock, (-5.0, 10.0)),
}
DIMS = (2, 10, 30)
EVALS_PER_DIM = 5_000            # presupuesto continuo = 5 000 · d


def continuous_budget(dim):
    return EVALS_PER_DIM * dim


# Umbral de "éxito" (eje Corrección de la scorecard).
# Rastrigin: 0,5, estrictamente por debajo del mínimo local más bajo (≈ 0,995), así
# que solo cuenta la cuenca global. CORRECCIÓN declarada en el REPORT: antes de correr
# lo fijamos en 1,0 con este mismo argumento, pero 0,995 < 1 y el umbral contaba como
# éxito quedar atrapado en ese mínimo local. Rosenbrock: 1e-2, dentro del valle.
SUCCESS = {"rastrigin": 0.5, "rosenbrock": 1e-2}


# =============================================================================
# TSP euclidiano
# =============================================================================

TSP_SIZES = (20, 30, 50)
EVALS_PER_CITY = 1_000           # presupuesto TSP = 1 000 · n tours evaluados
TSP_SUCCESS_GAP = 0.01           # éxito = a ≤ 1 % del mejor tour conocido


def tsp_budget(n):
    return EVALS_PER_CITY * n


class TSPInstance:
    """Puntos uniformes en [0,100]², distancia euclidiana. Una instancia por
    tamaño, sembrada con SEED + n para que sea reproducible."""

    def __init__(self, n, seed=None):
        self.n = n
        self.seed = SEED + n if seed is None else seed
        rng = np.random.default_rng(self.seed)
        self.pts = rng.uniform(0, 100, (n, 2))
        self.D = np.linalg.norm(self.pts[:, None, :] - self.pts[None, :, :], axis=-1)

    def length(self, tour):
        t = np.asarray(tour)
        return float(self.D[t, np.roll(t, -1)].sum())

    def valid(self, tour):
        t = np.asarray(tour)
        return t.shape == (self.n,) and np.array_equal(np.sort(t), np.arange(self.n))


def tsp_objective(inst):
    """Función objetivo que se envuelve en Budget; rechaza tours inválidos."""
    def f(tour):
        if not inst.valid(tour):
            raise ValueError("tour inválido")
        return inst.length(tour)
    return f
