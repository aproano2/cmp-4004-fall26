"""ABC adaptado de studios/week-11/swarm.py (Karaboga, 2007).

Cambios: firma común, sin instancia/azar global, mejor actualizado tras cada
evaluación y al reemplazar scouts; vecino distinto también en observadoras.
Mantiene empleadas, selección por calidad, un scout y defaults del studio.
"""
import numpy as np
from _comun import BudgetExhausted, Mejor, parametros, entero, verificar

DEFAULTS = dict(n_sources=20, limit=40)


def abc_optimize(budget, problema, rng, **params):
    verificar(problema, ('continuo',))
    p = parametros(DEFAULTS, params)
    entero(p['n_sources'], 'n_sources', 2)
    entero(p['limit'], 'limit', 0)
    n, d = p['n_sources'], problema.tamano
    lo, hi = problema.bounds
    x = rng.uniform(lo, hi, (n, d))
    mejor = Mejor(budget)
    try:
        fx = np.array([mejor.evaluar(xi) for xi in x])
        trials = np.zeros(n, dtype=int)
        def explorar(i):
            k = int(rng.integers(n-1))
            k += k >= i
            j = int(rng.integers(d))
            y = x[i].copy()
            y[j] = np.clip(x[i,j]+rng.uniform(-1,1)*(x[i,j]-x[k,j]), lo, hi)
            fy = mejor.evaluar(y)
            if fy < fx[i]:
                x[i], fx[i], trials[i] = y, fy, 0
            else:
                trials[i] += 1
        while not budget.exhausted():
            for i in range(n):
                explorar(i)
            fitness = np.array([1/(1+v) if v >= 0 else 1+abs(v) for v in fx])
            probs = fitness/fitness.sum()
            for _ in range(n):
                explorar(int(rng.choice(n, p=probs)))
            peor = int(trials.argmax())
            if trials[peor] > p['limit']:
                y = rng.uniform(lo, hi, d)
                fy = mejor.evaluar(y)
                x[peor], fx[peor], trials[peor] = y, fy, 0
    except BudgetExhausted:
        pass
    return mejor.x


abc = abc_optimize
ALGORITMOS = {'abc': abc_optimize}
