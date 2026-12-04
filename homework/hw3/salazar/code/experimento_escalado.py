"""Experimento de escalado para el Scorecard: 4 tamaños de TSP, 10 instancias cada uno.

La guía del Scorecard pide al menos cuatro tamaños y diez instancias por tamaño.
La comparación principal usa una instancia por tamaño (20, 30, 50); aquí
generamos 10 instancias nuevas para cada n en {20, 30, 50, 100}, con el mismo
protocolo (presupuesto 1 000 × n, defaults sin tocar, una semilla por instancia).

También medimos, sobre las mismas instancias y sin búsqueda, la mejor heurística
de construcción de cada brazo del experimento LLM (la de mejor entrenamiento),
junto con el vecino más cercano. Así se ve si lo aprendido en n = 30 escala.

Escribe results/escalado.csv con una fila por (método, n, instancia).
"""
import csv
import json
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from budget import Budget
from correr_todo import ALGORITMOS
from evaluador_heuristicas import CODIGO_NN, evaluar
from problemas import Problema, es_permutacion, largo_tour

RAIZ = Path(__file__).resolve().parents[1]
TAMANOS = (20, 30, 50, 100)
INSTANCIAS = 10
METODOS = ("ga", "sa", "aco", "aleatoria", "nn_2opt")


def instancia(n, k):
    pts = np.random.default_rng([n, k, 2026]).uniform(0, 100, (n, 2))
    return np.linalg.norm(pts[:, None] - pts[None, :], axis=-1)


def una(tarea):
    alg, n, k = tarea
    dist = instancia(n, k)
    f = largo_tour(dist)
    p = Problema("tsp", "tsp", n, 1000 * n, f, dist=dist)
    b = Budget(f, p.presupuesto)
    t0 = time.perf_counter()
    x = ALGORITMOS[alg](b, p, np.random.default_rng(k))
    dt = time.perf_counter() - t0
    assert b.used == p.presupuesto and es_permutacion(x, n)
    assert abs(f(x) - b.best) <= 1e-9 * max(1.0, b.best)
    return dict(metodo=alg, n=n, instancia=k, largo=repr(b.best), tiempo_s=f"{dt:.3f}")


def mejores_programas():
    """Programa de mejor entrenamiento de cada brazo del experimento LLM."""
    mejores = {}
    for linea in open(RAIZ / "results" / "llm_mejores_programas.jsonl", encoding="utf-8"):
        d = json.loads(linea)
        if d["brazo"] == "vecino_cercano":
            continue
        if d["brazo"] not in mejores or d["entrenamiento"] < mejores[d["brazo"]]["entrenamiento"]:
            mejores[d["brazo"]] = d
    progs = {"vecino_cercano": CODIGO_NN}
    progs.update({f"{b}_mejor": d["codigo"] for b, d in mejores.items()})
    return progs


def construcciones():
    filas = []
    for nombre, codigo in mejores_programas().items():
        for n in TAMANOS:
            conjunto = [instancia(n, k) for k in range(INSTANCIAS)]
            t0 = time.perf_counter()
            estado, largos, detalle = evaluar(codigo, conjunto, timeout=600)
            dt = (time.perf_counter() - t0) / INSTANCIAS
            assert estado == "ok", (nombre, n, estado, detalle)
            filas += [dict(metodo=nombre, n=n, instancia=k, largo=repr(v), tiempo_s=f"{dt:.3f}")
                      for k, v in enumerate(largos)]
    return filas


if __name__ == "__main__":
    tareas = [(a, n, k) for n in TAMANOS for a in METODOS for k in range(INSTANCIAS)]
    tareas.sort(key=lambda t: -(t[1] * (5 if t[0] == "aco" else 1)))
    with Pool(20) as pool:
        filas = pool.map(una, tareas, chunksize=1)
    filas += construcciones()
    with open(RAIZ / "results" / "escalado.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["metodo", "n", "instancia", "largo", "tiempo_s"])
        w.writeheader()
        w.writerows(filas)
    print("listo: results/escalado.csv,", len(filas), "filas")
