"""Run a suite and write raw CSVs to ../results.

    python run_experiments.py tsp_exact | continuous | tsp | hparam | pso_tuned
                              | posthoc | tsp_robust
"""
import itertools
import json
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

os.environ["OMP_NUM_THREADS"] = os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import algos_continuous as AC  # noqa: E402
import algos_tsp as AT  # noqa: E402
import config as C  # noqa: E402
import tsp_exact  # noqa: E402
from budget import Budget, BudgetExhausted  # noqa: E402
from problems import TSP, Continuous  # noqa: E402

RES = Path(__file__).resolve().parent.parent / "results"


def checkpoints(cap):
    log = np.logspace(0, np.log10(cap), 120)
    lin = np.linspace(cap / 100, cap, 100)
    return np.unique(np.round(np.concatenate([log, lin])).astype(int))


def run_one(job):
    kind, name, size, algo, seed, cap, params, optimum = job
    if kind == "tsp":
        instance = int(name.split("-")[1]) if "-" in name else 0
        problem = TSP(size, instance)
        fn = AT.ALGORITHMS[algo]
    else:
        problem = Continuous(name, size)
        fn = {**AC.ALGORITHMS, **AC.POSTHOC}[algo]
    budget = Budget(problem, cap)
    t0 = time.perf_counter()
    try:
        fn(budget, np.random.default_rng(seed), **params)
    except BudgetExhausted:
        pass
    wall = time.perf_counter() - t0
    assert budget.used == cap, f"{algo}: used {budget.used} of {cap}"
    check = float(problem.evaluate(budget.best_x))  # audit, not charged
    assert np.isclose(check, budget.best_f, rtol=1e-9, atol=1e-8)
    row = dict(problem=name, dim=size, algorithm=algo, seed=seed, cap=cap,
               evals_used=budget.used, best_f=check, wall_s=round(wall, 3),
               **params)
    if kind == "tsp":
        row["optimum"] = optimum
        row["gap_pct"] = max(0.0, 100 * (check / optimum - 1))
        for tag, pct in (("5pct", 5), ("1pct", 1), ("opt", 0)):
            target = optimum * (1 + pct / 100 + 1e-9)
            hit = [e for e, v in budget.events if v <= target]
            row[f"evals_to_{tag}"] = hit[0] if hit else np.nan
    row["best_x"] = json.dumps(np.asarray(budget.best_x).tolist())
    cp = checkpoints(cap)
    trace = pd.DataFrame(dict(problem=name, dim=size, algorithm=algo, seed=seed,
                              evals=cp, best_f=budget.trace(cp)))
    return row, trace


def execute(jobs, stem, traces=True):
    t0 = time.perf_counter()
    jobs = sorted(jobs, key=lambda j: -j[5])  # long jobs first
    rows, trs = [], []
    with Pool(os.cpu_count()) as pool:
        for k, (row, tr) in enumerate(pool.imap_unordered(run_one, jobs), 1):
            rows.append(row)
            if traces:
                trs.append(tr)
            if k % 100 == 0 or k == len(jobs):
                print(f"{stem}: {k}/{len(jobs)}  {time.perf_counter() - t0:.0f}s",
                      flush=True)
    keys = ["problem", "dim", "algorithm", "seed"] + [
        p for p in ("w", "c1", "swarm") if p in rows[0]]
    pd.DataFrame(rows).sort_values(keys).to_csv(RES / f"{stem}_final.csv", index=False)
    if traces:
        pd.concat(trs).sort_values(keys[:4] + ["evals"]).to_csv(
            RES / f"{stem}_traces.csv", index=False, float_format="%.10g")


def main(suite):
    RES.mkdir(exist_ok=True)
    if suite == "tsp_exact":
        rows = []
        for n in C.TSP_SIZES:
            p = TSP(n)
            length, tour = tsp_exact.solve(p.D)
            rows.append(dict(n=n, optimum=length, tour=json.dumps(tour),
                             coords=json.dumps(p.coords.tolist())))
            print(n, length, flush=True)
        pd.DataFrame(rows).to_csv(RES / "tsp_instances.csv", index=False)
    elif suite == "continuous":
        execute([("cont", f, d, a, s, C.cont_cap(d), {}, None)
                 for f, d, a, s in itertools.product(
                     C.CONT_FUNCS, C.DIMS, AC.ALGORITHMS, C.SEEDS)], "continuous")
    elif suite == "tsp":
        opt = pd.read_csv(RES / "tsp_instances.csv").set_index("n").optimum
        execute([("tsp", "tsp", n, a, s, C.tsp_cap(n), {}, float(opt[n]))
                 for n, a, s in itertools.product(
                     C.TSP_SIZES, AT.ALGORITHMS, C.SEEDS)], "tsp")
    elif suite == "hparam":
        g = C.PSO_GRID
        d = C.GRID_DIM
        execute([("cont", f, d, "PSO", s, C.cont_cap(d),
                  dict(w=w, c1=c, c2=c, swarm=n), None)
                 for f, w, c, n, s in itertools.product(
                     ["rastrigin", "rosenbrock"], g["w"], g["c"], g["swarm"],
                     C.TUNING_SEEDS)], "hparam_pso", traces=False)
    elif suite == "pso_tuned":
        # How much would tuning ONE algorithm have changed the ranking?
        h = pd.read_csv(RES / "hparam_pso_final.csv")
        med = h.groupby(["problem", "w", "c1", "swarm"]).best_f.median()
        jobs = []
        for f in ["rastrigin", "rosenbrock"]:
            w, c, n = med.loc[f].idxmin()
            jobs += [("cont", f, d, "PSO", s, C.cont_cap(d),
                      dict(w=float(w), c1=float(c), c2=float(c), swarm=int(n)), None)
                     for d in C.DIMS for s in C.SEEDS]
        execute(jobs, "pso_tuned", traces=False)
    elif suite == "posthoc":
        execute([("cont", f, d, a, s, C.cont_cap(d), {}, None)
                 for f, d, a, s in itertools.product(
                     C.CONT_FUNCS, C.DIMS, AC.POSTHOC, C.SEEDS)], "posthoc",
                traces=False)
    elif suite == "tsp_robust":
        jobs, inst = [], []
        for n, k in itertools.product(C.TSP_SIZES, C.EXTRA_INSTANCES):
            length, _ = tsp_exact.solve(TSP(n, k).D)
            inst.append(dict(n=n, instance=k, optimum=length))
            jobs += [("tsp", f"tsp-{k}", n, a, s, C.tsp_cap(n), {}, length)
                     for a, s in itertools.product(C.MAIN_TSP, C.ROBUST_SEEDS)]
        pd.DataFrame(inst).to_csv(RES / "tsp_robust_instances.csv", index=False)
        execute(jobs, "tsp_robust", traces=False)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1])
