"""ACO adaptado de studios/week-11/swarm.py (Dorigo, 1996).

Cambios: firma común, problema.dist en lugar de NC/DIST globales, solo solución
como retorno, sin tour_length fuera de Budget. Cada tour consume una evaluación,
incluso en una colonia parcial. Visibilidad en log evita desbordamientos y
permite ciudades coincidentes. Defaults y depósito simétrico del studio.
"""
import numpy as np
from _comun import BudgetExhausted, Mejor, parametros, entero, verificar

DEFAULTS = dict(n_ants=20, alpha=1.0, beta=2.0, rho=0.1, Q=100.0, elitist=False)


def aco(budget, problema, rng, **params):
    verificar(problema, ('tsp',))
    p = parametros(DEFAULTS, params)
    entero(p['n_ants'], 'n_ants')
    if not 0 < p['rho'] <= 1:
        raise ValueError('rho debe estar en (0,1]')
    if any(not np.isfinite(p[k]) or p[k] < 0 for k in ('alpha','beta','Q')):
        raise ValueError('alpha, beta y Q deben ser finitos y no negativos')
    n = problema.tamano
    dist = np.asarray(problema.dist)
    if (dist.shape != (n,n) or not np.all(np.isfinite(dist))
            or np.any(dist < 0) or not np.allclose(dist, dist.T)):
        raise ValueError('dist debe ser matriz simétrica, finita y no negativa')
    piso = 1e-12
    log_eta = -np.log(np.maximum(dist, piso))
    tau = np.ones((n,n))
    mejor = Mejor(budget)
    try:
        while not budget.exhausted():
            tours = []
            for _ in range(p['n_ants']):
                tour = [int(rng.integers(n))]
                disponibles = np.ones(n, dtype=bool)
                disponibles[tour[0]] = False
                for _ in range(n-1):
                    cand = np.flatnonzero(disponibles)
                    i = tour[-1]
                    logw = p['alpha']*np.log(np.maximum(tau[i,cand], piso))+p['beta']*log_eta[i,cand]
                    pesos = np.exp(logw-logw.max())
                    j = int(rng.choice(cand, p=pesos/pesos.sum()))
                    tour.append(j)
                    disponibles[j] = False
                largo = mejor.evaluar(tour)
                tours.append((tour, largo))
            tau *= 1-p['rho']
            depositantes = [(mejor.x, mejor.valor)] if p['elitist'] else tours
            for tour, largo in depositantes:
                deposito = p['Q']/max(largo, piso)
                a = np.asarray(tour)
                b = np.roll(a, -1)
                np.add.at(tau, (a,b), deposito)
                np.add.at(tau, (b,a), deposito)
    except BudgetExhausted:
        pass
    return mejor.x


ALGORITMOS = {'aco': aco}
