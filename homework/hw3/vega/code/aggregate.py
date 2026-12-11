"""Summarise the raw results written by run_all.py.

Run from homework/hw3/naranjo:

    python code/aggregate.py                  # reads results/*_final.csv
    python code/aggregate.py --results results_smoke

Writes to the same folder:

    summary.csv       per problem, size and method: runs, mean, std, median, Q1, Q3,
                      TSP gap to the best tour found by any method on that instance,
                      and wall-clock seconds per run (median and p95)
    random_check.csv  every method against random search on the same seeds/instances
    summary.md        the same numbers as Markdown tables, ready for REPORT.md

"Random is competitive" is flagged when random search reaches a better final
value than the method in at least 25% of paired runs, or when random's median
is not worse than the method's median. The threshold is a team choice; state it
in the report.
"""
import argparse
import csv
from collections import defaultdict
from pathlib import Path

import numpy as np

COMPETITIVE_WIN_RATE = 0.25
METHOD_ORDER = ("ga", "sa", "pso", "random", "hill_climbing", "nn_2opt")


def read_finals(folder):
    rows = []
    for path in sorted(folder.glob("*_final.csv")):
        with path.open(newline="") as file:
            for row in csv.DictReader(file):
                rows.append({"problem": row["problem"], "size": int(row["size"]),
                             "instance": int(row["instance_seed"]), "method": row["method"],
                             "seed": int(row["seed"]), "budget": int(row["budget"]),
                             "final": float(row["final_best"]), "seconds": float(row["seconds"])})
    if not rows:
        raise SystemExit(f"no *_final.csv files in {folder}/ - run code/run_all.py first")
    return rows


def best_known(rows):
    """Best final value per (problem, size, instance) over every method and seed."""
    best = {}
    for r in rows:
        key = (r["problem"], r["size"], r["instance"])
        best[key] = min(best.get(key, np.inf), r["final"])
    return best


def method_key(method):
    return METHOD_ORDER.index(method) if method in METHOD_ORDER else len(METHOD_ORDER)


def summarise(rows):
    best = best_known(rows)
    groups = defaultdict(list)
    for r in rows:
        groups[(r["problem"], r["size"], r["method"])].append(r)
    summary = []
    for (problem, size, method), runs in sorted(groups.items(),
                                                key=lambda kv: (kv[0][0], kv[0][1], method_key(kv[0][2]))):
        finals = np.array([r["final"] for r in runs])
        seconds = np.array([r["seconds"] for r in runs])
        q1, median, q3 = np.percentile(finals, [25, 50, 75])
        row = {"problem": problem, "size": size, "method": method, "budget": runs[0]["budget"],
               "runs": len(runs), "mean": finals.mean(),
               "std": finals.std(ddof=1) if len(finals) > 1 else 0.0,
               "median": median, "q1": q1, "q3": q3, "gap_median_pct": "", "gap_mean_pct": "",
               "seconds_median": np.median(seconds), "seconds_p95": np.percentile(seconds, 95)}
        if problem == "tsp":
            gaps = np.array([100 * (r["final"] / best[(problem, size, r["instance"])] - 1)
                             for r in runs])
            row["gap_median_pct"], row["gap_mean_pct"] = np.median(gaps), gaps.mean()
        summary.append(row)
    return summary


def random_check(rows):
    """Pair every method with random search on the same (instance, seed)."""
    finals = {(r["problem"], r["size"], r["instance"], r["seed"], r["method"]): r["final"]
              for r in rows}
    groups = defaultdict(list)
    for (problem, size, instance, seed, method), value in finals.items():
        if method == "random":
            continue
        random_value = finals.get((problem, size, instance, seed, "random"))
        if random_value is not None:
            groups[(problem, size, method)].append((value, random_value))
    checks = []
    for (problem, size, method), pairs in sorted(groups.items(),
                                                 key=lambda kv: (kv[0][0], kv[0][1], method_key(kv[0][2]))):
        values, randoms = np.array(pairs).T
        win_rate = float(np.mean(randoms < values))
        competitive = win_rate >= COMPETITIVE_WIN_RATE or np.median(randoms) <= np.median(values)
        checks.append({"problem": problem, "size": size, "method": method, "pairs": len(pairs),
                       "random_win_rate": win_rate, "method_median": np.median(values),
                       "random_median": np.median(randoms),
                       "random_competitive": "YES" if competitive else "no"})
    return checks


def fmt(value):
    return value if isinstance(value, str) else f"{value:.4g}"


def write_csv(path, rows):
    with path.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows({k: fmt(v) if isinstance(v, float) else v for k, v in r.items()}
                         for r in rows)


def markdown(summary, checks):
    lines = ["# Results summary", "",
             "Final best value per run. Median [Q1, Q3] and mean ± std over all seeds "
             "(and all instances for TSP). TSP gap = tour length above the best tour any "
             "method found on that instance.", ""]
    for problem in sorted({r["problem"] for r in summary}):
        tsp = problem == "tsp"
        lines += [f"## {problem}", "",
                  "| Size | Method | Runs | Median [Q1, Q3] | Mean ± std |"
                  + (" Median gap % |" if tsp else "") + " Median s / run |",
                  "|---|---|---|---|---|" + ("---|" if tsp else "") + "---|"]
        for r in (r for r in summary if r["problem"] == problem):
            lines.append(f"| {r['size']} | {r['method']} | {r['runs']} | "
                         f"{fmt(r['median'])} [{fmt(r['q1'])}, {fmt(r['q3'])}] | "
                         f"{fmt(r['mean'])} ± {fmt(r['std'])} |"
                         + (f" {fmt(r['gap_median_pct'])} |" if tsp else "")
                         + f" {fmt(r['seconds_median'])} |")
        lines.append("")
    flagged = [c for c in checks if c["random_competitive"] == "YES"]
    lines += ["## Is random search competitive?", "",
              f"Flag rule: random beats the method in >= {COMPETITIVE_WIN_RATE:.0%} of paired runs "
              "(same seed and instance), or random's median is not worse.", ""]
    if flagged:
        lines += ["| Problem | Size | Method | Random wins | Method median | Random median |",
                  "|---|---|---|---|---|---|"]
        lines += [f"| {c['problem']} | {c['size']} | {c['method']} | {c['random_win_rate']:.0%} | "
                  f"{fmt(c['method_median'])} | {fmt(c['random_median'])} |" for c in flagged]
    else:
        lines.append("No configuration where random search is competitive under this rule.")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--results", type=Path, default=Path("results"))
    args = parser.parse_args()
    rows = read_finals(args.results)
    summary, checks = summarise(rows), random_check(rows)
    write_csv(args.results / "summary.csv", summary)
    write_csv(args.results / "random_check.csv", checks)
    text = markdown(summary, checks)
    (args.results / "summary.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
