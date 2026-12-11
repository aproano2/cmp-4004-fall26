"""LLM arm, option B: an LLM tunes simulated annealing from its convergence history.

Run from homework/hw3/naranjo (Ollama must be serving config.LLM_MODEL):

    python code/llm_tuner.py                        # all tuners, all problems
    python code/llm_tuner.py --tuners grid random   # without the LLM
    python code/llm_tuner.py --backend echo         # plumbing test, NOT results

Three tuners search the same space, SA's (initial temperature, step), and each
may evaluate exactly config.TUNER_CONFIGS configurations:

    llm     the model sees the problem, the SA rules and, for every configuration
            tried so far, its median final value and median best-so-far curve;
            it answers with the next configuration as JSON
    random  log-uniform samples from the same box
    grid    a cell-centred 4 x 3 grid in log space over the same box

Equal budget = equal number of configurations, each scored by the same 5 SA
runs (config.TUNING_SEEDS) at the full evaluation budget. So every tuner spends
the same number of objective evaluations; the LLM additionally spends tokens
and wall-clock, which are logged per call. The configuration each tuner picks
is then re-run on the reported seeds/instances (test), with the default SA, the
best configuration of the full hyperparameter grid and the LLM's first answer
(no feedback yet, "llm_zero_shot") as references.

Outputs (results/):
    tuning_history.csv    one row per (problem, tuner, repeat, configuration)
    tuning_runs.csv       every SA run behind those scores (all tuning seeds)
    tuning_llm_calls.csv  every model call: tokens, seconds, parse status, raw text
    tuning_test.csv       every test run of each tuner's chosen configuration
Model responses are cached in .llm_cache/ (commit it: it is the audit trail).
"""
import argparse
import csv
import json
import math
import os
import re
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import config
from sa_tuning import (CHECKPOINTS, RUN_HEADER, evaluate, problem_name, run_row,
                       write_csv)

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))                          # for `aicourse`
from aicourse import LLM                               # noqa: E402
from aicourse.cache import cache_key                   # noqa: E402

T_LO, T_HI = config.SA_TEMPERATURE_RANGE
S_LO, S_HI = config.SA_STEP_RANGE
DEFAULT_SA = (1.0, 0.1)                                # optimization.simulated_annealing defaults

PROBLEM_TEXT = {
    "rastrigin": ("the Rastrigin function in {n} dimensions, x in [-5.12, 5.12]^{n}. "
                  "It is highly multimodal (a regular grid of local minima)."),
    "rosenbrock": ("the Rosenbrock function in {n} dimensions, x in [-5, 10]^{n}. "
                   "Its minimum lies at the end of a long, narrow, curved valley."),
    "tsp": ("a travelling salesman problem with {n} random cities in the unit square. "
            "A solution is a vector of {n} random keys in [0, 1]; sorting the keys "
            "gives the visiting order, and the objective is the closed tour length."),
}

PROMPT = """You are tuning a simulated annealing (SA) optimizer. Lower objective values are better.

Problem: {problem}
Each SA run gets {budget} objective evaluations.
SA rules: every iteration perturbs ALL coordinates with Gaussian noise of standard deviation step * (upper bound - lower bound), clipped to the bounds. A better candidate is always accepted; a worse one is accepted with probability exp(-delta / T). T falls linearly from the initial temperature to 0 over the budget.

You choose two parameters (both can span several orders of magnitude):
- temperature: initial temperature T, between {t_lo:g} and {t_hi:g}
- step: noise size as a fraction of the variable range, between {s_lo:g} and {s_hi:g}

Configurations tried so far (each scored by {runs} SA runs; values are medians; "best@p%" is the best value found after p% of the budget):
{history}

You may try {k} configurations in total; this is number {i}. Propose the next configuration.
Answer with ONE line of JSON only, for example {{"temperature": 3.0, "step": 0.05, "reason": "one short sentence"}}"""

RETRY = ("\n\nYour previous answer could not be used ({error}). "
         "Reply with ONE line of JSON only, with numeric \"temperature\" and \"step\".")

HISTORY_HEADER = ["problem", "size", "tuner", "repeat", "iteration", "temperature", "step",
                  "status", "score", "best_score_so_far", "sa_seconds"]
CALL_HEADER = ["problem", "size", "repeat", "iteration", "attempt", "status", "temperature",
               "step", "reason", "tokens_in", "tokens_out", "llm_seconds", "wall_seconds", "cached",
               "response"]
TEST_HEADER = ["problem", "size", "tuner", "repeat", "temperature", "step", "seed",
               "instance_seed", "budget", "final_best", "seconds"]


def fmt(x):
    return f"{x:.4g}"


def describe_history(history):
    if not history:
        return "(none yet)"
    lines = []
    for i, h in enumerate(history, 1):
        curve = " ".join(f"best@{int(f * 100)}%={fmt(v)}" for f, v in zip(CHECKPOINTS, h["curve"]))
        lines.append(f"#{i}: temperature={fmt(h['temperature'])} step={fmt(h['step'])} "
                     f"-> final {fmt(h['score'])} | {curve}")
    best = min(range(len(history)), key=lambda j: history[j]["score"])
    lines.append(f"Best so far: #{best + 1} with final {fmt(history[best]['score'])}.")
    return "\n".join(lines)


def build_prompt(problem, size, history, i):
    return PROMPT.format(problem=PROBLEM_TEXT[problem].format(n=size),
                         budget=config.budget_for(size), t_lo=T_LO, t_hi=T_HI,
                         s_lo=S_LO, s_hi=S_HI, runs=len(config.TUNING_SEEDS),
                         history=describe_history(history), k=config.TUNER_CONFIGS, i=i)


def parse_proposal(text):
    """Lenient on syntax, strict on content. Returns (T, step, reason, status) or raises."""
    for match in re.finditer(r"\{[^{}]*\}", text, re.S):
        try:
            obj = json.loads(match.group(0))
        except json.JSONDecodeError:
            continue
        try:
            t, s = float(obj["temperature"]), float(obj["step"])
        except (KeyError, TypeError, ValueError):
            continue
        if not (math.isfinite(t) and math.isfinite(s)) or t <= 0 or s <= 0:
            raise ValueError(f"non-positive or non-finite values {t}, {s}")
        clipped = (min(max(t, T_LO), T_HI), min(max(s, S_LO), S_HI))
        status = "ok" if clipped == (t, s) else "clipped"
        return clipped[0], clipped[1], str(obj.get("reason", ""))[:300], status
    raise ValueError("no JSON object with numeric temperature and step")


def log_uniform(rng, lo, hi):
    return float(10 ** rng.uniform(math.log10(lo), math.log10(hi)))


def grid_configs():
    nt, ns = config.TUNER_GRID_SHAPE

    def centres(lo, hi, n):
        a, b = math.log10(lo), math.log10(hi)
        return [float(10 ** (a + (b - a) * (k + 0.5) / n)) for k in range(n)]
    return [(t, s) for t in centres(T_LO, T_HI, nt) for s in centres(S_LO, S_HI, ns)]


class Tuning:
    """Shared evaluator with memoisation: a repeated configuration costs a slot, not a rerun."""

    def __init__(self, pool):
        self.pool, self.memo, self.run_rows = pool, {}, []

    def score(self, problem, size, t, s, tag):
        key = (problem, size, t, s)
        if key not in self.memo:
            runs = evaluate(self.pool, problem, size, t, s)
            finals = [r["final_best"] for r in runs]
            curve = np.median([r["checkpoints"] for r in runs], axis=0).tolist()
            self.memo[key] = dict(score=float(np.median(finals)), curve=curve,
                                  seconds=sum(r["seconds"] for r in runs), runs=runs)
        result = self.memo[key]
        self.run_rows.extend(list(tag) + run_row(r) for r in result["runs"])
        return result


def run_tuner(tuning, problem, size, tuner, repeat, propose, history_rows):
    history = []
    for i in range(1, config.TUNER_CONFIGS + 1):
        t, s, status = propose(problem, size, history, i)
        if status == "ok" and any(math.isclose(t, h["temperature"]) and
                                  math.isclose(s, h["step"]) for h in history):
            status = "duplicate"
        res = tuning.score(problem, size, t, s, (tuner, repeat, i))
        history.append(dict(temperature=t, step=s, score=res["score"], curve=res["curve"]))
        best = min(h["score"] for h in history)
        history_rows.append([problem, size, tuner, repeat, i, t, s, status, res["score"],
                             best, res["seconds"]])
    return min(history, key=lambda h: h["score"]), history[0]


def llm_proposer(llm, repeat, calls):
    fallback_rng = np.random.default_rng(10_000 + repeat)

    def propose(problem, size, history, i):
        prompt = build_prompt(problem, size, history, i)
        for attempt in (1, 2):
            r = llm.complete(prompt, seed=repeat)
            meta = r.meta or {}
            seconds = meta.get("total_duration", 0) / 1e9 or r.elapsed   # Ollama's own timer
            wall = r.elapsed                                             # client wall-clock
            if r.cached:      # a cache hit costs nothing now; report what the real call cost
                record = llm.cache.get(cache_key(llm.backend, llm.model, prompt,
                                                 llm.temperature, repeat)) or {}
                wall = record.get("elapsed", 0.0)
            row = [problem, size, repeat, i, attempt, "", "", "", "",
                   meta.get("prompt_eval_count", ""), meta.get("eval_count", ""),
                   seconds, wall, r.cached, r.text]
            try:
                if r.error:
                    raise ValueError(r.error)
                t, s, reason, status = parse_proposal(r.text)
                row[5:9] = [status, t, s, reason]
                calls.append(row)
                return t, s, status
            except ValueError as exc:
                row[5] = "parse_error"
                row[8] = str(exc)[:200]
                calls.append(row)
                prompt = prompt + RETRY.format(error=str(exc)[:120])
        # Two unusable answers: spend the slot on a random configuration, and say so.
        return log_uniform(fallback_rng, T_LO, T_HI), log_uniform(fallback_rng, S_LO, S_HI), "fallback"
    return propose


def random_proposer(repeat):
    rng = np.random.default_rng(repeat)

    def propose(problem, size, history, i):
        return log_uniform(rng, T_LO, T_HI), log_uniform(rng, S_LO, S_HI), "ok"
    return propose


def grid_proposer():
    configs = grid_configs()

    def propose(problem, size, history, i):
        t, s = configs[i - 1]
        return t, s, "ok"
    return propose


def oracle_grid(path):
    """Best (median over tuning seeds) configuration of the full hyperparameter grid."""
    if not path.exists():
        return {}
    scores = {}
    with path.open(newline="") as file:
        for row in csv.DictReader(file):
            key = (row["problem"], int(row["size"]), float(row["temperature"]), float(row["step"]))
            scores.setdefault(key, []).append(float(row["final_best"]))
    best = {}
    for (problem, size, t, s), finals in scores.items():
        m = float(np.median(finals))
        if (problem, size) not in best or m < best[(problem, size)][0]:
            best[(problem, size)] = (m, t, s)
    return {k: (t, s) for k, (_, t, s) in best.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tuners", nargs="+", default=["grid", "random", "llm"],
                        choices=["grid", "random", "llm"])
    parser.add_argument("--repeats", type=int, default=config.TUNER_REPEATS)
    parser.add_argument("--backend", default="ollama", choices=["ollama", "echo"])
    parser.add_argument("--model", default=config.LLM_MODEL)
    parser.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    parser.add_argument("--out", type=Path, default=Path("results"))
    parser.add_argument("--no-test", action="store_true", help="skip re-running on test seeds")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    prefix = "" if args.backend == "ollama" else f"{args.backend}_"

    history_rows, calls, chosen = [], [], []
    start = time.perf_counter()
    with Pool(args.workers) as pool:
        tuning = Tuning(pool)
        for problem, size in config.TUNING_PROBLEMS:
            name = problem_name(problem, size)
            for tuner in args.tuners:
                repeats = 1 if tuner == "grid" else args.repeats   # grid is deterministic
                for rep in range(repeats):
                    if tuner == "llm":
                        llm = LLM(backend=args.backend, model=args.model,
                                  cache_dir=str(ROOT / ".llm_cache"),
                                  temperature=config.LLM_TEMPERATURE, seed=rep, timeout=600)
                        propose = llm_proposer(llm, rep, calls)
                    elif tuner == "random":
                        propose = random_proposer(rep)
                    else:
                        propose = grid_proposer()
                    best, first = run_tuner(tuning, problem, size, tuner, rep, propose,
                                            history_rows)
                    chosen.append((problem, size, tuner, rep, best["temperature"], best["step"]))
                    if tuner == "llm":
                        # The model's first answer saw no feedback: the "LLM alone" column.
                        chosen.append((problem, size, "llm_zero_shot", rep,
                                       first["temperature"], first["step"]))
                    print(f"  {name} {tuner} #{rep}: best T={fmt(best['temperature'])} "
                          f"step={fmt(best['step'])} score={fmt(best['score'])} "
                          f"({time.perf_counter() - start:.0f} s)", flush=True)
            # Write after every problem so a long LLM run leaves partial results behind.
            write_csv(args.out / f"{prefix}tuning_history.csv", HISTORY_HEADER, history_rows)
            write_csv(args.out / f"{prefix}tuning_runs.csv",
                      ["tuner", "repeat", "iteration"] + RUN_HEADER, tuning.run_rows)
            if "llm" in args.tuners:
                write_csv(args.out / f"{prefix}tuning_llm_calls.csv", CALL_HEADER, calls)

        if args.no_test:
            return 0
        oracle = oracle_grid(args.out / "hparam_sa_runs.csv")
        for problem, size in config.TUNING_PROBLEMS:
            chosen.append((problem, size, "default", 0) + DEFAULT_SA)
            if (problem, size) in oracle:
                chosen.append((problem, size, "full_grid", 0) + oracle[(problem, size)])
        test_rows, test_memo = [], {}
        for problem, size, tuner, rep, t, s in chosen:
            key = (problem, size, t, s)
            if key not in test_memo:
                test_memo[key] = evaluate(pool, problem, size, t, s, test=True)
            test_rows.extend([problem, size, tuner, rep, t, s, r["seed"], r["instance_seed"],
                              r["budget"], r["final_best"], r["seconds"]] for r in test_memo[key])
        write_csv(args.out / f"{prefix}tuning_test.csv", TEST_HEADER, test_rows)
    print(f"Done in {(time.perf_counter() - start) / 60:.1f} min; "
          f"{len(calls)} model calls, {len(test_memo)} configurations tested.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
