"""TSP con instancias de 20/30/50 ciudades, ACO adaptado y baselines
"""
import numpy as np
from swarm import SEED, Budget, BudgetExhausted, make_tsp

def make_instance(n_cities):
    """Misma generación del Studio (puntos uniformes en 100x100, semilla SEED)."""
    pts, D = make_tsp(n_cities=n_cities, seed=SEED)
    return pts, D

def tour_length_fn(D):
    def tour_length(tour):
        t = np.asarray(tour)
        return float(D[t, np.roll(t, -1)].sum())
    return tour_length

def make_budget(D, max_evals):
    return Budget(tour_length_fn(D), max_evals)

#ACO 

def aco(budget, D, rng=None, n_ants=20, alpha=1.0, beta=2.0, rho=0.1, Q=100.0,
        stats=None):
    rng = rng or np.random.default_rng(SEED)
    n = len(D)
    tau = np.ones((n, n))
    eta = 1.0 / D
    best_tour, best_len = None, float("inf")

    try:
        while not budget.exhausted():
            tours = []
            for _ in range(n_ants):
                start = int(rng.integers(n))
                tour = [start]
                unvisited = set(range(n)) - {start}
                while unvisited:
                    i = tour[-1]
                    cand = np.fromiter(unvisited, int)
                    wts = (tau[i, cand] ** alpha) * (eta[i, cand] ** beta)
                    total = wts.sum()
                    probs = wts / total if total > 0 else np.ones(len(cand)) / len(cand)
                    j = int(rng.choice(cand, p=probs))
                    tour.append(j)
                    unvisited.discard(j)
                L = budget(tour)
                tours.append((tour, L))
                if L < best_len:
                    best_tour, best_len = tour, L

            if stats is not None:
                edges = set()
                for tour, _ in tours:
                    for k in range(n):
                        edges.add(frozenset((tour[k], tour[(k + 1) % n])))
                stats.setdefault("distinct_edges", []).append(len(edges))

            tau *= (1.0 - rho)                              #evaporación
            for tour, L in tours:                           #depósito (todas las hormigas)
                dep = Q / L
                for k in range(n):
                    a, b = tour[k], tour[(k + 1) % n]
                    tau[a, b] += dep
                    tau[b, a] += dep
    except BudgetExhausted:
        pass
    return best_tour


def aco_no_pheromone(budget, D, rng=None, **kw):
    """Ablación: α = 0. Las hormigas ignoran τ y solo siguen la visibilidad 1/d.
    Es una construcción voraz aleatorizada SIN memoria entre iteraciones.
    Sirve para medir cuánto aporta la "memoria de aristas" (la parte de hormiga)."""
    return aco(budget, D, rng=rng, alpha=0.0, **kw)

#Baselines

def random_tours(budget, D, rng=None):
    """Búsqueda aleatoria: permutaciones uniformes hasta agotar el presupuesto."""
    rng = rng or np.random.default_rng(SEED)
    n = len(D)
    try:
        while not budget.exhausted():
            budget(rng.permutation(n))
    except BudgetExhausted:
        pass


def nearest_neighbour(D, start):
    n = len(D)
    unvisited = set(range(n)) - {start}
    tour = [start]
    while unvisited:
        last = tour[-1]
        nxt = min(unvisited, key=lambda j: D[last, j])
        tour.append(nxt)
        unvisited.discard(nxt)
    return np.array(tour)


def nn_2opt(budget, D, rng=None):
    """Vecino más cercano + 2-opt (primera mejora), con reinicios.

    Cada vecino 2-opt candidato se evalúa como ruta completa con el Budget,
    igual que en SA. Cuando 2-opt llega a un óptimo local y queda presupuesto,
    reinicia desde vecino más cercano con otra ciudad inicial (en orden aleatorio
    según la semilla); si ya usó todas, reinicia desde rutas aleatorias.
    Así la baseline usa TODO el presupuesto, igual que los metaheurísticos.
    """
    rng = rng or np.random.default_rng(SEED)
    n = len(D)
    starts = list(rng.permutation(n))
    try:
        while not budget.exhausted():
            tour = nearest_neighbour(D, int(starts.pop())) if starts else rng.permutation(n)
            L = budget(tour)
            improved = True
            while improved:
                improved = False
                for i in range(1, n - 1):
                    for j in range(i + 1, n):
                        cand = tour.copy()
                        cand[i:j + 1] = cand[i:j + 1][::-1]
                        Lc = budget(cand)
                        if Lc < L - 1e-12:
                            tour, L = cand, Lc
                            improved = True
    except BudgetExhausted:
        pass
