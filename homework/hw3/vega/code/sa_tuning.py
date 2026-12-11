"""SA hyperparameter study (Part 2): grid over initial temperature x step size.

Run from homework/hw3/naranjo:

    python code/sa_tuning.py                 # -> results/hparam_sa_runs.csv

Every configuration in config.HPARAM_TEMPERATURES x config.HPARAM_STEPS is run
with the 5 tuning seeds (config.TUNING_SEEDS) on each problem in
config.TUNING_PROBLEMS, at the same evaluation budget as the main study. TSP
uses its own tuning instances (config.TUNING_TSP_INSTANCE_SEEDS), so nothing
here is tuned on the instances that are reported.

The SA run itself is `optimization.simulated_annealing`, unchanged. This module
also holds the evaluator that the tuners in llm_tuner.py share.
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
from optimization import Budget, make_problem, simulated_annealing

NO_INSTANCE = -1
CHECKPOINTS = (0.01, 0.1, 0.25, 0.5, 1.0)     # budget fractions shown as "convergence history"
RUN_HEADER = ["problem", "size", "temperature", "step", "seed", "instance_seed",
              "budget", "final_best"] + [f"best_at_{int(f * 100)}pct" for f in CHECKPOINTS] + ["seconds"]


def problem_name(problem, size):
    return f"{problem}_{'n' if problem == 'tsp' else 'd'}{size}"


def seed_pairs(problem, test=False):
    """(seed, instance_seed) pairs: 5 tuning pairs, or the reported runs if test=True."""
    if test:
        seeds = list(config.SEEDS)
        if problem == "tsp":
            return [(s, i) for i in config.TSP_INSTANCE_SEEDS for s in seeds]
        return [(s, NO_INSTANCE) for s in seeds]
    seeds = list(config.TUNING_SEEDS)
    if problem == "tsp":
        return list(zip(seeds, config.TUNING_TSP_INSTANCE_SEEDS))
    return [(s, NO_INSTANCE) for s in seeds]


def sa_job(job):
    """One SA run. Returns (final best, best-so-far at each checkpoint, seconds)."""
    problem, size, instance_seed, seed, temperature, step = job
    prob = make_problem(problem, size, 0 if instance_seed == NO_INSTANCE else instance_seed)
    cap = config.budget_for(size)
    budget = Budget(prob.objective, cap)
    start = time.perf_counter()
    simulated_annealing(budget, size, prob.bounds, np.random.default_rng(seed),
                        temperature=temperature, step=step)
    seconds = time.perf_counter() - start
    if budget.used != cap:
        raise RuntimeError(f"{job} used {budget.used} evaluations, cap is {cap}")
    marks = [budget.trace[max(0, int(round(f * cap)) - 1)] for f in CHECKPOINTS]
    return budget.best, marks, seconds


def evaluate(pool, problem, size, temperature, step, test=False):
    """Run one configuration on all its seeds. Returns one dict per run."""
    pairs = seed_pairs(problem, test)
    jobs = [(problem, size, inst, seed, temperature, step) for seed, inst in pairs]
    results = pool.map(sa_job, jobs) if pool else list(map(sa_job, jobs))
    return [dict(problem=problem, size=size, temperature=temperature, step=step,
                 seed=seed, instance_seed=inst, budget=config.budget_for(size),
                 final_best=final, checkpoints=marks, seconds=secs)
            for (seed, inst), (final, marks, secs) in zip(pairs, results)]


def run_row(r):
    return ([r["problem"], r["size"], r["temperature"], r["step"], r["seed"],
             r["instance_seed"], r["budget"], r["final_best"]] + list(r["checkpoints"])
            + [r["seconds"]])


def write_csv(path, header, rows):
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(rows)
    os.replace(tmp, path)


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    parser.add_argument("--out", type=Path, default=Path("results") / "hparam_sa_runs.csv")
    args = parser.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    grid = [(t, s) for t in config.HPARAM_TEMPERATURES for s in config.HPARAM_STEPS]
    print(f"SA grid: {len(grid)} configs x {len(config.TUNING_SEEDS)} seeds "
          f"x {len(config.TUNING_PROBLEMS)} problems")
    start = time.perf_counter()
    rows = []
    with Pool(args.workers) as pool:
        for problem, size in config.TUNING_PROBLEMS:
            for temperature, step in grid:
                rows.extend(run_row(r) for r in evaluate(pool, problem, size, temperature, step))
            print(f"  {problem_name(problem, size)} done ({time.perf_counter() - start:.0f} s)")
    write_csv(args.out, RUN_HEADER, rows)
    print(f"{len(rows)} runs -> {args.out}")


if __name__ == "__main__":
    sys.exit(main())
