"""PSO adaptado de studios/week-11/swarm.py (Kennedy y Eberhart, 1995).

Cambios: firma común, bounds/dim desde problema, devuelve solo solución;
actualiza el mejor tras CADA evaluación (incluida una población parcial).
Se mantiene la inercia lineal y el clamp de velocidad obligatorio del studio.
"""
import numpy as np
from _comun import BudgetExhausted, Mejor, parametros, entero, verificar

DEFAULTS = dict(n=30, w=(0.9, 0.4), c1=1.5, c2=1.5, clamp=True)


def pso(budget, problema, rng, **params):
    verificar(problema, ('continuo',))
    p = parametros(DEFAULTS, params)
    entero(p['n'], 'n')
    if p['clamp'] is not True:
        raise ValueError('El protocolo exige clamp=True')
    if len(p['w']) != 2 or not np.all(np.isfinite(p['w'])):
        raise ValueError('w requiere dos valores finitos')
    if any(not np.isfinite(p[k]) or p[k] < 0 for k in ('c1', 'c2')):
        raise ValueError('c1 y c2 deben ser finitos y no negativos')
    n, dim = p['n'], problema.tamano
    lo, hi = problema.bounds
    x = rng.uniform(lo, hi, (n, dim))
    v = rng.uniform(-1, 1, (n, dim))
    vmax = 0.2*(hi-lo)
    mejor = Mejor(budget)
    try:
        valores = np.array([mejor.evaluar(xi) for xi in x])
        personales = x.copy()
        total = max(1, budget.max_evals // n)
        t = 0
        while not budget.exhausted():
            wt = p['w'][0]+(p['w'][1]-p['w'][0])*min(1.0, t/total)
            r1, r2 = rng.random((n, dim)), rng.random((n, dim))
            v = wt*v+p['c1']*r1*(personales-x)+p['c2']*r2*(mejor.x-x)
            v = np.clip(v, -vmax, vmax)
            x = np.clip(x+v, lo, hi)
            for i in range(n):
                valor = mejor.evaluar(x[i])
                if valor < valores[i]:
                    personales[i], valores[i] = x[i].copy(), valor
            t += 1
    except BudgetExhausted:
        pass
    return mejor.x


ALGORITMOS = {'pso': pso}
