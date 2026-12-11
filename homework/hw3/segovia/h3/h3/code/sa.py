"""Recocido simulado (SA) 
Usa `Budget` y `BudgetExhausted` de swarm.py para contar evaluaciones. Dos variantes con la misma lógica:
  * sa_continuous: perturbación gaussiana; misma firma que pso/random_search/
    hill_climbing, así que se puede agregar directo a METHODS en run_continuous.
  * sa_tsp: movimiento 2-opt
"""
import math
import numpy as np
from swarm import SEED, BudgetExhausted

def _metropolis(delta, T, rng):
    """Acepta siempre si mejora; si empeora, con probabilidad exp(-delta/T)."""
    if delta <= 0:
        return True
    if T <= 0:
        return False
    return rng.random() < math.exp(-delta / T)

def _initial_temperature(uphill_deltas, p_accept=0.8):
    """T0 tal que un empeoramiento promedio se acepte con probabilidad p_accept."""
    ups = [d for d in uphill_deltas if d > 0]
    if not ups:
        return 1.0
    return -float(np.mean(ups)) / math.log(p_accept)

# SA continuo
def sa_continuous(budget, dim, bounds=(-5.12, 5.12), rng=None,
                  step0=0.1, step_end=0.001, t_ratio=1e-8, n_calib=20):
    """SA sobre R^dim.  Calibración: probamos t_ratio en {1e-4, 1e-6, 1e-8} y step0 en {0.1, 0.03} con semillas 1-3,
    Rastrigin/Rosenbrock en 10D y 30D. 
    """
    if rng is None:
        rng = np.random.default_rng(SEED)
    lo, hi = bounds
    width = hi - lo

    try:
        x = rng.uniform(lo, hi, size=dim)
        fx = budget(x)

        #Calibración: algunos vecinos con el paso inicial para estimar T0
        deltas = []
        for _ in range(n_calib):
            y = np.clip(x + rng.normal(0, step0 * width, size=dim), lo, hi)
            deltas.append(budget(y) - fx)
        T0 = _initial_temperature(deltas)

        remaining = max(1, budget.max_evals - budget.used)
        alpha = t_ratio ** (1.0 / remaining)                  # T_k = T0 * alpha^k
        step_decay = (step_end / step0) ** (1.0 / remaining)

        T, step = T0, step0
        while not budget.exhausted():
            #Mueve todas las coordenadas: en Rosenbrock las variables están acopladas y mover una sola a la vez avanza muy lento por el valle
            y = np.clip(x + rng.normal(0, step * width / math.sqrt(dim), size=dim),
                        lo, hi)
            fy = budget(y)
            if _metropolis(fy - fx, T, rng):
                x, fx = y, fy
            T *= alpha
            step *= step_decay
    except BudgetExhausted:
        pass
    return x

#SA para TSP

def sa_tsp(budget, n_cities, rng=None, t_ratio=1e-3, n_calib=50):
    """SA sobre permutaciones. t_ratio elegido entre {1e-2, 1e-3, 1e-4} con semillas 1-3 en 30 y 50 ciudades. Arranca de una ruta aleatoria (no KNN) para que SA no reciba ayuda del heurístico del problema."""
    if rng is None:
        rng = np.random.default_rng(SEED)

    def two_opt_move(tour):
        i, j = sorted(rng.choice(n_cities, size=2, replace=False))
        if i == 0 and j == n_cities - 1:  #invertir todo = misma ruta
            i, j = 1, n_cities - 1
        new = tour.copy()
        new[i:j + 1] = new[i:j + 1][::-1]
        return new

    tour = rng.permutation(n_cities)
    try:
        L = budget(tour)
        deltas = [budget(two_opt_move(tour)) - L for _ in range(n_calib)]
        T0 = _initial_temperature(deltas)

        remaining = max(1, budget.max_evals - budget.used)
        alpha = t_ratio ** (1.0 / remaining)
        T = T0
        while not budget.exhausted():
            cand = two_opt_move(tour)
            Lc = budget(cand)
            if _metropolis(Lc - L, T, rng):
                tour, L = cand, Lc
            T *= alpha
    except BudgetExhausted:
        pass
    return tour
