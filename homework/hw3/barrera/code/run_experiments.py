"""Parte 2: bake-off con presupuesto igual + estudio de hiperparámetros.

Uso (desde la carpeta barrera/):
    python code/run_experiments.py bks        # mejor tour conocido (referencia TSP)
    python code/run_experiments.py bakeoff    # 20 semillas × todos los algoritmos
    python code/run_experiments.py hyper      # grilla del GA, 5 semillas por punto
    python code/run_experiments.py tuned      # GA con la mejor celda de la grilla (aparte)
    python code/run_experiments.py ablation   # Rastrigin desplazado y rotado (control)
    python code/run_experiments.py all

Salidas crudas en results/ (una fila por corrida y semilla; nada promediado):
    bakeoff_runs.csv         problema, dim/n, algoritmo, semilla, presupuesto, mejor valor...
    convergence.csv          mejor-hasta-ahora en ~60 puntos del eje de EVALUACIONES
    hyper_ga_runs.csv        grilla del GA (población × sigma de mutación)
    bakeoff_ga_tuned_runs.csv  GA ajustado (pop 20, σ 0,1), mismas semillas, aparte
    tsp_bks.csv              mejor tour conocido por tamaño (no compite)
"""
import csv
import os
import sys
import time
import zlib
from multiprocessing import get_context
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import continuous as C          # noqa: E402
import tsp_algs as T            # noqa: E402
from problems import (CONTINUOUS, DIMS, TSP_SIZES, Budget, TSPInstance,  # noqa: E402
                      continuous_budget, make_transformed, tsp_budget, tsp_objective)

ROOT = Path(__file__).resolve().parent.parent
try:                                  # consola de Windows: acentos y flechas
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass
RES = ROOT / "results"
SEEDS = list(range(100, 120))        # 20 semillas; 0–2 se gastaron en el piloto del SA
HYPER_SEEDS = list(range(200, 205))  # 5 semillas por punto de la grilla
N_CHECK = 60


def checkpoints(max_evals):
    """~60 puntos log-espaciados en el eje de evaluaciones (incluye el último)."""
    pts = np.unique(np.geomspace(1, max_evals, N_CHECK).astype(int))
    return pts


def _seed_for(seed, *tags):
    """Semilla por corrida: depende de la semilla y del problema, NO del algoritmo,
    así todos los algoritmos de una misma semilla arrancan con el mismo generador."""
    return seed * 100_003 + zlib.crc32("|".join(map(str, tags)).encode()) % 100_000


def run_one(job):
    kind, prob, size, algo, seed, kwargs = job
    if kind == "cont":
        if "+" in prob:                       # ablación: "rastrigin+shift" / "rastrigin+shift+rot"
            base, *mods = prob.split("+")
            f = make_transformed(CONTINUOUS[base][0], size, shift="shift" in mods,
                                 rotate="rot" in mods)
            bounds = CONTINUOUS[base][1]
        else:
            f, bounds = CONTINUOUS[prob]
        budget = Budget(f, continuous_budget(size))
        fn = C.ALGORITHMS[algo] if algo in C.ALGORITHMS else getattr(C, algo)
        rng = np.random.default_rng(_seed_for(seed, prob, size))
        t0 = time.perf_counter()
        fn(budget, size, bounds, rng, **kwargs)
    else:
        inst = TSPInstance(size)
        budget = Budget(tsp_objective(inst), tsp_budget(size))
        fn = T.ALGORITHMS[algo]
        rng = np.random.default_rng(_seed_for(seed, prob, size))
        t0 = time.perf_counter()
        fn(budget, inst, rng, **kwargs)
    wall = time.perf_counter() - t0
    tr = np.asarray(budget.trace)
    cps = checkpoints(budget.max_evals)
    conv = [(int(c), float(tr[min(c, len(tr)) - 1])) for c in cps if len(tr) > 0]
    return {"kind": kind, "problem": prob, "size": size, "algo": algo, "seed": seed,
            "budget": budget.max_evals, "evals_used": budget.used, "best": budget.best,
            "wall_s": round(wall, 4), "params": repr(kwargs) if kwargs else "default",
            "conv": conv}


def _pool_map(jobs, procs=None):
    procs = procs or max(1, (os.cpu_count() or 2))
    out = []
    with get_context("spawn").Pool(procs) as pool:
        for k, r in enumerate(pool.imap_unordered(run_one, jobs, chunksize=1), 1):
            out.append(r)
            if k % 50 == 0 or k == len(jobs):
                print(f"  {k}/{len(jobs)} corridas", flush=True)
    return out


def cmd_bks():
    RES.mkdir(exist_ok=True)
    rows = []
    for n in TSP_SIZES:
        inst = TSPInstance(n)
        t0 = time.perf_counter()
        tour, L = T.best_known_tour(inst, restarts=300)
        rows.append({"n": n, "instance_seed": inst.seed, "bks_length": round(L, 4),
                     "method": "300 reinicios de 2-opt+Or-opt (delta, sin presupuesto)",
                     "tour": " ".join(map(str, tour)),
                     "wall_s": round(time.perf_counter() - t0, 1)})
        print(f"  n={n}: {L:.2f}", flush=True)
    _write(RES / "tsp_bks.csv", rows)


def cmd_bakeoff():
    jobs = []
    for prob in CONTINUOUS:
        for d in DIMS:
            for algo in C.ALGORITHMS:
                for s in SEEDS:
                    jobs.append(("cont", prob, d, algo, s, {}))
    for n in TSP_SIZES:
        for algo in T.ALGORITHMS:
            for s in SEEDS:
                jobs.append(("tsp", "tsp", n, algo, s, {}))
    # orden: las más caras primero para repartir mejor entre procesos
    jobs.sort(key=lambda j: -(j[2] * (3 if j[3] in ("ACO", "GA") else 1)))
    print(f"bake-off: {len(jobs)} corridas", flush=True)
    res = _pool_map(jobs)
    _save_runs(res, RES / "bakeoff_runs.csv", RES / "convergence.csv")


def cmd_hyper():
    """GA desde cero: población × sigma de mutación, en Rastrigin-10 y Rosenbrock-10."""
    pops = [20, 50, 100, 200]
    sigmas = [0.01, 0.03, 0.1, 0.3]
    jobs = []
    for prob in ("rastrigin", "rosenbrock"):
        for p in pops:
            for sg in sigmas:
                for s in HYPER_SEEDS:
                    jobs.append(("cont", prob, 10, "GA", s, {"pop_size": p, "sigma": sg}))
    print(f"hiperparámetros: {len(jobs)} corridas", flush=True)
    res = _pool_map(jobs)
    rows = []
    for r in res:
        kw = eval(r["params"])                        # dict que nosotros mismos escribimos
        rows.append({"problem": r["problem"], "dim": r["size"], "pop_size": kw["pop_size"],
                     "sigma": kw["sigma"], "seed": r["seed"], "budget": r["budget"],
                     "evals_used": r["evals_used"], "best": r["best"], "wall_s": r["wall_s"]})
    rows.sort(key=lambda r: (r["problem"], r["pop_size"], r["sigma"], r["seed"]))
    _write(RES / "hyper_ga_runs.csv", rows)


def cmd_tuned():
    """GA con la mejor configuración de la grilla (pop 20, σ 0,1), en TODAS las
    configuraciones continuas y con las MISMAS 20 semillas del bake-off. Se guarda
    aparte: la tabla principal compara configuraciones por defecto (ver REPORT §7)."""
    jobs = [("cont", prob, d, "GA", s, {"pop_size": 20, "sigma": 0.1})
            for prob in CONTINUOUS for d in DIMS for s in SEEDS]
    print(f"GA ajustado: {len(jobs)} corridas", flush=True)
    res = _pool_map(jobs)
    for r in res:
        r["algo"] = "GA-tuned"
    _save_runs(res, RES / "bakeoff_ga_tuned_runs.csv", RES / "convergence_ga_tuned.csv")


def cmd_ablation():
    """¿El ABC gana Rastrigin por separabilidad / óptimo centrado, o por las abejas?
    Mismo protocolo (presupuesto 5 000·d, 20 semillas) sobre Rastrigin desplazado y
    desplazado+rotado, d = 10 y 30."""
    jobs = [("cont", prob, d, algo, s, {})
            for prob in ("rastrigin+shift", "rastrigin+shift+rot")
            for d in (10, 30) for algo in C.ALGORITHMS for s in SEEDS]
    print(f"ablación de estructura: {len(jobs)} corridas", flush=True)
    res = _pool_map(jobs)
    _save_runs(res, RES / "ablation_structure_runs.csv", RES / "convergence_ablation.csv")


def _save_runs(res, runs_path, conv_path):
    res.sort(key=lambda r: (r["kind"], r["problem"], r["size"], r["algo"], r["seed"]))
    runs, conv = [], []
    for r in res:
        runs.append({k: r[k] for k in ("kind", "problem", "size", "algo", "seed", "budget",
                                        "evals_used", "best", "wall_s", "params")})
        for e, b in r["conv"]:
            conv.append({"problem": r["problem"], "size": r["size"], "algo": r["algo"],
                         "seed": r["seed"], "evals": e, "best_so_far": b})
    _write(runs_path, runs)
    _write(conv_path, conv)


def _write(path, rows):
    path.parent.mkdir(exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"  → {path.relative_to(ROOT)} ({len(rows)} filas)", flush=True)


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    t0 = time.time()
    if what in ("bks", "all"):
        cmd_bks()
    if what in ("bakeoff", "all"):
        cmd_bakeoff()
    if what in ("hyper", "all"):
        cmd_hyper()
    if what in ("tuned", "all"):
        cmd_tuned()
    if what in ("ablation", "all"):
        cmd_ablation()
    print(f"listo en {time.time() - t0:.0f} s")
