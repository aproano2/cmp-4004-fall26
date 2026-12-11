"""Las dos baselines obligatorias, con la misma firma y el mismo presupuesto.

- aleatoria: puntos uniformes (continuo) o permutaciones al azar (TSP).
- hill_climbing: hill climbing con reinicios (continuo).
- nn_2opt: vecino más cercano + 2-opt con reinicios (TSP).

Toda candidata puntuada pasa por budget(x), igual que en las metaheurísticas.
"""
import numpy as np

from _comun import BudgetExhausted, Mejor, parametros, verificar

DEFAULTS_ALEATORIA = {}
DEFAULTS_HC = dict(paso=0.1, fallos=50, paso_min=1e-6)
DEFAULTS_NN = {}


def aleatoria(budget, problema, rng, **params):
    verificar(problema, ("continuo", "tsp"))
    parametros(DEFAULTS_ALEATORIA, params)
    mejor = Mejor(budget)
    try:
        while not budget.exhausted():
            if problema.tipo == "continuo":
                lo, hi = problema.bounds
                mejor.evaluar(rng.uniform(lo, hi, problema.tamano))
            else:
                mejor.evaluar(rng.permutation(problema.tamano).tolist())
    except BudgetExhausted:
        pass
    return mejor.x


def hill_climbing(budget, problema, rng, **params):
    """Hill climbing con reinicios: acepta solo mejoras.

    Paso gaussiano de tamaño paso·(hi−lo); tras `fallos` intentos seguidos sin
    mejora, el paso se reduce a la mitad. Cuando el paso baja de paso_min·(hi−lo)
    estamos en un óptimo local y reiniciamos desde un punto al azar. Reducir el
    paso le da una oportunidad justa de refinar, como hacen SA y PSO.
    """
    verificar(problema, ("continuo",))
    p = parametros(DEFAULTS_HC, params)
    lo, hi = problema.bounds
    d = problema.tamano
    mejor = Mejor(budget)
    try:
        while not budget.exhausted():
            x = rng.uniform(lo, hi, d)
            fx = mejor.evaluar(x)
            paso, sin_mejora = p["paso"] * (hi - lo), 0
            while paso >= p["paso_min"] * (hi - lo):
                y = np.clip(x + rng.normal(0, paso, d), lo, hi)
                fy = mejor.evaluar(y)
                if fy < fx:
                    x, fx, sin_mejora = y, fy, 0
                else:
                    sin_mejora += 1
                    if sin_mejora >= p["fallos"]:
                        paso, sin_mejora = paso / 2, 0
    except BudgetExhausted:
        pass
    return mejor.x


def _vecino_cercano(dist, inicio):
    n = len(dist)
    tour, libres = [inicio], np.ones(n, dtype=bool)
    libres[inicio] = False
    for _ in range(n - 1):
        cand = np.flatnonzero(libres)
        j = int(cand[np.argmin(dist[tour[-1], cand])])
        tour.append(j)
        libres[j] = False
    return tour


def nn_2opt(budget, problema, rng, **params):
    """Vecino más cercano desde una ciudad al azar y luego 2-opt de primera mejora.

    Cada tour 2-opt candidato cuenta como 1 evaluación (lo puntúa budget). Al
    llegar a un óptimo local 2-opt reiniciamos desde otra ciudad inicial; cuando
    ya usamos todas, desde una permutación al azar.
    """
    verificar(problema, ("tsp",))
    parametros(DEFAULTS_NN, params)
    n = problema.tamano
    inicios = list(rng.permutation(n))
    mejor = Mejor(budget)
    try:
        while not budget.exhausted():
            if inicios:
                tour = _vecino_cercano(problema.dist, int(inicios.pop()))
            else:
                tour = rng.permutation(n).tolist()
            largo = mejor.evaluar(tour)
            mejoro = True
            while mejoro:
                mejoro = False
                pares = [(i, j) for i in range(1, n - 1) for j in range(i + 1, n)]
                for k in rng.permutation(len(pares)):
                    i, j = pares[k]
                    cand = tour[:i] + tour[i:j + 1][::-1] + tour[j + 1:]
                    lc = mejor.evaluar(cand)
                    if lc < largo - 1e-12:
                        tour, largo, mejoro = cand, lc, True
                        break
    except BudgetExhausted:
        pass
    return mejor.x


ALGORITMOS = {"aleatoria": aleatoria, "hill_climbing": hill_climbing, "nn_2opt": nn_2opt}
DEFAULTS = {"aleatoria": DEFAULTS_ALEATORIA, "hill_climbing": DEFAULTS_HC, "nn_2opt": DEFAULTS_NN}
