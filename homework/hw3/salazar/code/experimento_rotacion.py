"""Experimento extra: ¿ABC gana en Rastrigin por las abejas o por la separabilidad?

ABC mueve UNA coordenada por vez; eso es ideal si la función es separable (cada
coordenada se puede optimizar sola), como Rastrigin. Si rotamos el espacio con
una matriz ortogonal fija, Rastrigin deja de ser separable pero conserva su
multimodalidad y su óptimo (en 0). Si la ventaja de ABC viene de la separabilidad,
debería desaparecer al rotar.

Control adicional: Rastrigin desplazada (óptimo movido a un punto fijo lejos del
centro, sin rotar). Si algún método ganaba solo porque el óptimo está en el
centro del dominio, debería perder su ventaja al desplazar.

Mismo protocolo: dim 10, 100 000 evaluaciones, semillas 0..9, defaults sin tocar.
"""
import csv
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from budget import Budget
from problemas import Problema, rastrigin
from correr_todo import ALGORITMOS

RAIZ = Path(__file__).resolve().parents[1]
D, PRESUPUESTO = 10, 100_000
Q, _ = np.linalg.qr(np.random.default_rng(12345).normal(size=(D, D)))


def rastrigin_rotada(x):
    return rastrigin(Q @ np.asarray(x))


DESPLAZAMIENTO = np.random.default_rng(54321).uniform(-2.0, 2.0, D)


def rastrigin_desplazada(x):
    return rastrigin(np.asarray(x) - DESPLAZAMIENTO)


FUNCIONES = {"original": rastrigin, "rotada": rastrigin_rotada, "desplazada": rastrigin_desplazada}


def una(tarea):
    alg, variante, s = tarea
    f = FUNCIONES[variante]
    p = Problema("rastrigin_" + variante, "continuo", D, PRESUPUESTO, f)
    b = Budget(f, PRESUPUESTO)
    ALGORITMOS[alg](b, p, np.random.default_rng(s))
    assert b.used == PRESUPUESTO
    return dict(algoritmo=alg, variante=variante, semilla=s, mejor_valor=repr(b.best))


if __name__ == "__main__":
    tareas = [(a, v, s) for a in ("abc", "ga", "pso", "sa", "hill_climbing", "aleatoria")
              for v in FUNCIONES for s in range(10)]
    with Pool(12) as pool:
        filas = pool.map(una, tareas)
    with open(RAIZ / "results" / "rotacion.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["algoritmo", "variante", "semilla", "mejor_valor"])
        w.writeheader()
        w.writerows(filas)
    for a in ("abc", "ga", "pso", "sa", "hill_climbing", "aleatoria"):
        for v in FUNCIONES:
            vals = [float(r["mejor_valor"]) for r in filas if r["algoritmo"] == a and r["variante"] == v]
            q1, m, q3 = np.percentile(vals, [25, 50, 75])
            print(f"{a:14s} {v:9s} mediana {m:10.4g} IQR [{q1:.4g}, {q3:.4g}]")
