"""Corrida principal del HW3: todos los métodos × 9 problemas × 10 semillas.

Escribe, todo crudo:
  results/finales.csv  una fila por corrida
  results/trazas.csv   100 puntos por corrida (cada 1 % del presupuesto)

Uso:  python correr_todo.py [--semillas 10] [--procesos 8] [--solo ga,sa]
Cada corrida es independiente (proceso aparte, rng propio), así que el orden de
ejecución en paralelo no cambia ningún resultado.
"""
import argparse
import csv
import json
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from budget import Budget
from problemas import todos_los_problemas, es_permutacion
import alg_ga, alg_sa, alg_pso, alg_abc, alg_aco, baselines

RAIZ = Path(__file__).resolve().parents[1]
METAHEURISTICAS = {**alg_ga.ALGORITMOS, **alg_sa.ALGORITMOS, **alg_pso.ALGORITMOS,
                   **alg_abc.ALGORITMOS, **alg_aco.ALGORITMOS}
ALGORITMOS = {**METAHEURISTICAS, **baselines.ALGORITMOS}
DEFAULTS = {"ga": alg_ga.DEFAULTS, "sa": alg_sa.DEFAULTS, "pso": alg_pso.DEFAULTS,
            "abc": alg_abc.DEFAULTS, "aco": alg_aco.DEFAULTS, **baselines.DEFAULTS}
APLICA = {"continuo": ["ga", "sa", "pso", "abc", "aleatoria", "hill_climbing"],
          "tsp": ["ga", "sa", "aco", "aleatoria", "nn_2opt"]}
CAMPOS_FINALES = ["algoritmo", "problema", "tamano", "semilla", "presupuesto",
                  "evals_usadas", "mejor_valor", "tiempo_s", "params"]
CAMPOS_TRAZAS = ["algoritmo", "problema", "tamano", "semilla", "eval", "mejor_hasta_ahora"]
PUNTOS_TRAZA = 100


def puntos_traza(presupuesto):
    return [int(np.ceil(k * presupuesto / PUNTOS_TRAZA)) for k in range(1, PUNTOS_TRAZA + 1)]


def una_corrida(tarea):
    alg, indice, semilla = tarea
    p = todos_los_problemas()[indice]
    b = Budget(p.f, p.presupuesto)
    t0 = time.perf_counter()
    x = ALGORITMOS[alg](b, p, np.random.default_rng(semilla))
    dt = time.perf_counter() - t0
    # Revisiones del contrato: presupuesto completo y solución válida y coherente.
    assert b.used == p.presupuesto, (alg, p.nombre, p.tamano, b.used)
    if p.tipo == "tsp":
        assert es_permutacion(x, p.tamano)
    else:
        lo, hi = p.bounds
        assert np.all(np.asarray(x) >= lo) and np.all(np.asarray(x) <= hi)
    assert abs(p.f(x) - b.best) <= 1e-9 * max(1.0, abs(b.best))
    final = dict(algoritmo=alg, problema=p.nombre, tamano=p.tamano, semilla=semilla,
                 presupuesto=p.presupuesto, evals_usadas=b.used, mejor_valor=repr(b.best),
                 tiempo_s=f"{dt:.3f}", params=json.dumps(DEFAULTS[alg], sort_keys=True))
    trazas = [dict(algoritmo=alg, problema=p.nombre, tamano=p.tamano, semilla=semilla,
                   eval=e, mejor_hasta_ahora=repr(b.trace[e - 1]))
              for e in puntos_traza(p.presupuesto)]
    return final, trazas


def tareas(semillas, solo=None):
    out = []
    for i, p in enumerate(todos_los_problemas()):
        for alg in APLICA[p.tipo]:
            if solo and alg not in solo:
                continue
            out += [(alg, i, s) for s in range(semillas)]
    # Primero las corridas largas, para repartir mejor la carga.
    presup = [p.presupuesto for p in todos_los_problemas()]
    return sorted(out, key=lambda t: -presup[t[1]])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--semillas", type=int, default=10)
    ap.add_argument("--procesos", type=int, default=8)
    ap.add_argument("--solo", type=lambda s: set(s.split(",")))
    ap.add_argument("--salida", type=Path, default=RAIZ / "results")
    a = ap.parse_args()
    lista = tareas(a.semillas, a.solo)
    print(f"{len(lista)} corridas con {a.procesos} procesos", flush=True)
    finales, trazas = [], []
    t0 = time.time()
    with Pool(a.procesos) as pool:
        for k, (fin, tr) in enumerate(pool.imap_unordered(una_corrida, lista), 1):
            finales.append(fin)
            trazas += tr
            if k % 20 == 0 or k == len(lista):
                print(f"{k}/{len(lista)} ({time.time() - t0:.0f} s)", flush=True)
    clave = lambda r: (r["problema"], int(r["tamano"]), r["algoritmo"], int(r["semilla"]))
    finales.sort(key=clave)
    trazas.sort(key=lambda r: clave(r) + (int(r["eval"]),))
    a.salida.mkdir(parents=True, exist_ok=True)
    for nombre, filas, campos in (("finales.csv", finales, CAMPOS_FINALES),
                                  ("trazas.csv", trazas, CAMPOS_TRAZAS)):
        with open(a.salida / nombre, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=campos)
            w.writeheader()
            w.writerows(filas)
    print("listo:", a.salida)


if __name__ == "__main__":
    main()
