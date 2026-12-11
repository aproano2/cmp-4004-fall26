"""GA implementado desde cero: torneo, elitismo, BLX-alfa/OX y mutación.

pmut es por gen en continuo y por individuo en TSP. No se consulta f directamente.
Incluso las generaciones incompletas actualizan la mejor solución evaluada.
"""
import numpy as np
from _comun import (BudgetExhausted, Mejor, parametros, entero, probabilidad,
                    verificar, inversion)

DEFAULTS = dict(pop=50, pmut=0.05, torneo=3, pcruce=0.9, alfa=0.5, sigma=0.1)


def ox(a, b, rng):
    """Order crossover: preserva un segmento de a y el orden relativo de b."""
    n = len(a)
    if n < 2:
        return list(a)
    i, j = sorted(rng.choice(n, 2, replace=False))
    j += 1
    hijo = [None] * n
    hijo[i:j] = a[i:j]
    usados = set(a[i:j])
    restantes = [b[k % n] for k in range(j, j+n) if b[k % n] not in usados]
    posiciones = list(range(j, n)) + list(range(i))
    for k, v in zip(posiciones, restantes):
        hijo[k] = int(v)
    return hijo


def ga(budget, problema, rng, **params):
    verificar(problema, ('continuo', 'tsp'))
    p = parametros(DEFAULTS, params)
    entero(p['pop'], 'pop', 2)
    entero(p['torneo'], 'torneo')
    for k in ('pmut', 'pcruce'):
        probabilidad(p[k], k)
    for k in ('alfa', 'sigma'):
        if not np.isfinite(p[k]) or p[k] < 0:
            raise ValueError(f'{k} debe ser finito y no negativo')
    n, d = p['pop'], problema.tamano
    continuo = problema.tipo == 'continuo'
    if continuo:
        lo, hi = problema.bounds
    mejor = Mejor(budget)
    poblacion, valores = [], []
    try:
        for _ in range(n):
            x = rng.uniform(lo, hi, d) if continuo else rng.permutation(d).tolist()
            valores.append(mejor.evaluar(x))
            poblacion.append(x)
        valores = np.asarray(valores)
        while not budget.exhausted():
            nueva = [poblacion[int(valores.argmin())].copy()]
            nuevos = [float(valores.min())]  # El élite ya está evaluado.
            for _ in range(n-1):
                indices = rng.integers(n, size=(2, p['torneo']))
                ia, ib = indices[np.arange(2), valores[indices].argmin(axis=1)]
                a, b = poblacion[ia], poblacion[ib]
                hijo = a.copy()
                if rng.random() < p['pcruce']:
                    if continuo:
                        minimo, maximo = np.minimum(a, b), np.maximum(a, b)
                        rango = maximo-minimo
                        hijo = rng.uniform(minimo-p['alfa']*rango,
                                           maximo+p['alfa']*rango)
                    else:
                        hijo = ox(a, b, rng)
                if continuo:
                    mascara = rng.random(d) < p['pmut']
                    hijo = np.clip(hijo + mascara*rng.normal(0, p['sigma']*(hi-lo), d), lo, hi)
                elif rng.random() < p['pmut']:
                    hijo = inversion(hijo, rng)
                nuevos.append(mejor.evaluar(hijo))
                nueva.append(hijo)
            poblacion, valores = nueva, np.asarray(nuevos)
    except BudgetExhausted:
        pass
    return mejor.x


ALGORITMOS = {'ga': ga}
