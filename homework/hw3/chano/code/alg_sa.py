"""SA desde cero: calibración pagada, vecino gaussiano/2-opt, frío exponencial."""
import numpy as np
from _comun import (BudgetExhausted, Mejor, parametros, entero, verificar, inversion)

DEFAULTS = dict(paso=0.1, calibracion=20, aceptacion=0.8, fraccion_final=0.001)


def sa(budget, problema, rng, **params):
    verificar(problema, ('continuo', 'tsp'))
    p = parametros(DEFAULTS, params)
    entero(p['calibracion'], 'calibracion')
    if not np.isfinite(p['paso']) or p['paso'] <= 0:
        raise ValueError('paso debe ser positivo')
    for k in ('aceptacion', 'fraccion_final'):
        if not 0 < p[k] < 1:
            raise ValueError(f'{k} debe estar entre 0 y 1, sin extremos')
    continuo = problema.tipo == 'continuo'
    d = problema.tamano
    if continuo:
        lo, hi = problema.bounds
    def vecino(x):
        if continuo:
            return np.clip(x+rng.normal(0, p['paso']*(hi-lo), d), lo, hi)
        return inversion(x, rng)  # Invertir un segmento es un movimiento 2-opt.
    mejor = Mejor(budget)
    try:
        x = rng.uniform(lo, hi, d) if continuo else rng.permutation(d).tolist()
        fx = mejor.evaluar(x)
        positivos = []
        for _ in range(p['calibracion']):
            y = vecino(x)
            fy = mejor.evaluar(y)
            delta = fy-fx
            if delta > 0:
                positivos.append(delta)
            if fy < fx:
                x, fx = y, fy
        escala = np.mean(positivos) if positivos else max(abs(fx), 1.0)
        t0 = max(float(escala / -np.log(p['aceptacion'])), np.finfo(float).tiny)
        inicio = budget.used
        restantes = max(1, budget.max_evals-inicio-1)
        while not budget.exhausted():
            fraccion = min(1.0, (budget.used-inicio)/restantes)
            temperatura = t0 * p['fraccion_final']**fraccion
            y = vecino(x)
            fy = mejor.evaluar(y)
            delta = fy-fx
            if delta <= 0 or rng.random() < np.exp(-delta/temperatura):
                x, fx = y, fy
    except BudgetExhausted:
        pass
    return mejor.x


ALGORITMOS = {'sa': sa}
