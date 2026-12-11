"""Soporte provisional para ejecutar la entrega antes de la base de Daniel.

Los algoritmos prefieren budget.py; el estudio prefiere problemas.py.
Este archivo no sustituye los archivos pendientes del responsable de integración.
Budget reproduce el contrato de studios/week-11/swarm.py.
"""
from dataclasses import dataclass
import numpy as np


class BudgetExhausted(Exception):
    pass


class Budget:
    def __init__(self, f, max_evals):
        self.f, self.max_evals, self.used = f, max_evals, 0
        self.best = float('inf')
        self.trace = []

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


@dataclass
class Problema:
    nombre: str
    tipo: str
    tamano: int
    presupuesto: int
    f: object
    bounds: tuple = (-5.12, 5.12)
    dist: object = None


def todos_los_problemas():
    """Instancias LOCALES. Regenerar el estudio si las de Daniel difieren."""
    problemas = []
    for nombre in ('rastrigin', 'rosenbrock'):
        for d in (2, 10, 30):
            if nombre == 'rastrigin':
                def f(x):
                    x = np.asarray(x)
                    return float(10 * len(x) + np.sum(x*x - 10*np.cos(2*np.pi*x)))
            else:
                def f(x):
                    x = np.asarray(x)
                    return float(np.sum(100*(x[1:]-x[:-1]**2)**2 + (1-x[:-1])**2))
            problemas.append(Problema(nombre, 'continuo', d, 10000*d, f))
    for n in (20, 30, 50):
        # Semilla del studio, independiente de la semilla de cada algoritmo.
        pts = np.random.default_rng(20250806).uniform(0, 100, (n, 2))
        dist = np.linalg.norm(pts[:, None]-pts[None, :], axis=-1)
        def f(tour, dist=dist):
            a = np.asarray(tour, dtype=int)
            return float(dist[a, np.roll(a, -1)].sum())
        problemas.append(Problema('tsp', 'tsp', n, 1000*n, f, dist=dist))
    return problemas
