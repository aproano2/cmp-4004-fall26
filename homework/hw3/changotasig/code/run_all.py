"""Run the full HW3 comparison defined in config.py and write raw CSVs.

Run from homework/hw3/naranjo:

    python code/run_all.py                         # full study -> results/
    python code/run_all.py --part continuous       # only Rastrigin and Rosenbrock
    python code/run_all.py --part tsp              # only TSP
    python code/run_all.py --seeds 2 --instances 2 --dims 2 10 --tsp-sizes 20 --out results_smoke

For every problem and size it writes two files:

    {name}_trace.csv   best-so-far every budget/200 evaluations, every run (raw curves)
    {name}_final.csv   one row per run: final best value and wall-clock seconds

A group whose two files already exist is skipped, so an interrupted study can
be resumed by running the same command again. Use --force to recompute.
"""
import argparse
import csv
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import config
from baselines import hill_climbing, nn_two_opt, tsp_distances
from optimization import ALGORITHMS, Budget, logged_trace, make_problem

CONTINUOUS_METHODS = ("ga", "sa", "pso", "random", "hill_climbing")
TSP_METHODS = ("ga", "sa", "pso", "random", "nn_2opt")
NO_INSTANCE = -1          # continuous problems have no instance; written as -1

TRACE_HEADER = ["problem", "size", "instance_seed", "method", "seed", "budget",
                "evaluation", "best"]
FINAL_HEADER = ["problem", "size", "instance_seed", "method", "seed", "budget",
                "final_best", "seconds"]


def run_one(job):
    """Run one (problem, size, instance, method, seed) and return its rows."""
    problem_name, size, instance_seed, method, seed = job
    problem = make_problem(problem_name, size, 0 if instance_seed == NO_INSTANCE else instance_seed)
    cap = config.budget_for(size)
    budget = Budget(problem.objective, cap)
    rng = np.random.default_rng(seed)
    start = time.perf_counter()
    if method == "hill_climbing":
        hill_climbing(budget, size, problem.bounds, rng)
    elif method == "nn_2opt":
        nn_two_opt(budget, tsp_distances(size, instance_seed), rng)
    else:
        ALGORITHMS[method](budget, size, problem.bounds, rng)
    seconds = time.perf_counter() - start
    if budget.used != cap:
        raise RuntimeError(f"{job} used {budget.used} evaluations, cap is {cap}")
    key = [problem_name, size, instance_seed, method, seed, cap]
    trace = [key + [evaluation, best]
             for evaluation, best in logged_trace(budget.trace, config.log_every(cap))]
    return trace, key + [budget.best, seconds]


def build_groups(args):
    seeds = list(config.SEEDS)[:args.seeds]
    instances = list(config.TSP_INSTANCE_SEEDS)[:args.instances]
    groups = []
    if args.part in ("continuous", "all"):
        for problem in config.CONTINUOUS_PROBLEMS:
            for dim in args.dims:
                jobs = [(problem, dim, NO_INSTANCE, m, s)
                        for m in CONTINUOUS_METHODS for s in seeds]
                groups.append((f"{problem}_d{dim}", jobs))
    if args.part in ("tsp", "all"):
        for n in sorted(args.tsp_sizes):          # biggest (slowest) instance last
            jobs = [("tsp", n, i, m, s) for i in instances for m in TSP_METHODS for s in seeds]
            groups.append((f"tsp_n{n}", jobs))
    return groups


def write_csv(path, header, rows):
    """Write to a temporary file first, so a crash never leaves a half-written result."""
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(rows)
    os.replace(tmp, path)


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--part", choices=("all", "continuous", "tsp"), default="all")
    parser.add_argument("--dims", type=int, nargs="+", default=list(config.CONTINUOUS_DIMS))
    parser.add_argument("--tsp-sizes", type=int, nargs="+", default=list(config.TSP_SIZES))
    parser.add_argument("--seeds", type=int, default=len(config.SEEDS),
                        help="use only the first K algorithm seeds (for quick checks)")
    parser.add_argument("--instances", type=int, default=len(config.TSP_INSTANCE_SEEDS),
                        help="use only the first K TSP instances (for quick checks)")
    parser.add_argument("--workers", type=int, default=os.cpu_count() or 1,
                        help="parallel processes (1 = no multiprocessing, easier to debug)")
    parser.add_argument("--out", type=Path, default=Path("results"))
    parser.add_argument("--force", action="store_true", help="recompute groups that already exist")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    groups = build_groups(args)
    total_runs = sum(len(jobs) for _, jobs in groups)
    print(f"{len(groups)} groups, {total_runs} runs, {args.workers} worker(s) -> {args.out}/")
    pool = Pool(args.workers) if args.workers > 1 else None
    study_start = time.perf_counter()
    try:
        for name, jobs in groups:
            trace_path = args.out / f"{name}_trace.csv"
            final_path = args.out / f"{name}_final.csv"
            if trace_path.exists() and final_path.exists() and not args.force:
                print(f"  {name}: already done, skipping (use --force to recompute)")
                continue
            group_start = time.perf_counter()
            results = (pool.imap_unordered(run_one, jobs) if pool else map(run_one, jobs))
            traces, finals = [], []
            for done, (trace, final) in enumerate(results, 1):
                traces.extend(trace)
                finals.append(final)
                if done % max(1, len(jobs) // 10) == 0 or done == len(jobs):
                    print(f"\r  {name}: {done}/{len(jobs)} runs", end="", flush=True)
            order = lambda row: (row[3], row[2], row[4])        # method, instance, seed
            traces.sort(key=lambda row: order(row) + (row[6],))
            finals.sort(key=order)
            write_csv(trace_path, TRACE_HEADER, traces)
            write_csv(final_path, FINAL_HEADER, finals)
            print(f"  ({time.perf_counter() - group_start:.0f} s)")
    finally:
        if pool:
            pool.close()
            pool.join()
    print(f"Done in {(time.perf_counter() - study_start) / 60:.1f} min.")


if __name__ == "__main__":          # required on Windows for multiprocessing
    sys.exit(main())
