"""Los 9 problemas del HW3 con sus presupuestos.

- Rastrigin y Rosenbrock en dimensión 2, 10 y 30, dominio [-5.12, 5.12]^d
  (el mismo de la semana 11). Presupuesto 10 000 × dimensión (regla CEC).
- TSP euclidiano con 20, 30 y 50 ciudades uniformes en [0, 100]^2, semilla
  20250806 (la del studio). Presupuesto 1 000 × ciudades.

Las instancias son idénticas a las del soporte provisional con el que se corrió
el estudio de hiperparámetros, así que ese estudio sigue siendo válido.
"""
from dataclasses import dataclass

import numpy as np

SEMILLA_TSP = 20250806
DIMENSIONES = (2, 10, 30)
CIUDADES = (20, 30, 50)


def rastrigin(x):
    x = np.asarray(x)
    return float(10 * len(x) + np.sum(x * x - 10 * np.cos(2 * np.pi * x)))


def rosenbrock(x):
    x = np.asarray(x)
    return float(np.sum(100 * (x[1:] - x[:-1] ** 2) ** 2 + (1 - x[:-1]) ** 2))


@dataclass
class Problema:
    nombre: str
    tipo: str
    tamano: int
    presupuesto: int
    f: object
    bounds: tuple = (-5.12, 5.12)
    dist: object = None
    puntos: object = None


def instancia_tsp(n):
    pts = np.random.default_rng(SEMILLA_TSP).uniform(0, 100, (n, 2))
    dist = np.linalg.norm(pts[:, None] - pts[None, :], axis=-1)
    return pts, dist


def largo_tour(dist):
    def f(tour):
        a = np.asarray(tour, dtype=int)
        return float(dist[a, np.roll(a, -1)].sum())
    return f


def todos_los_problemas():
    problemas = []
    for nombre, f in (("rastrigin", rastrigin), ("rosenbrock", rosenbrock)):
        for d in DIMENSIONES:
            problemas.append(Problema(nombre, "continuo", d, 10_000 * d, f))
    for n in CIUDADES:
        pts, dist = instancia_tsp(n)
        problemas.append(Problema("tsp", "tsp", n, 1_000 * n, largo_tour(dist),
                                  dist=dist, puntos=pts))
    return problemas


def obtener(nombre, tamano):
    for p in todos_los_problemas():
        if p.nombre == nombre and p.tamano == tamano:
            return p
    raise KeyError((nombre, tamano))


def es_permutacion(tour, n):
    return sorted(int(c) for c in tour) == list(range(n))
