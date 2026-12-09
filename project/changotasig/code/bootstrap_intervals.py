"""Reproduce the instance-cluster intervals in the report.

Run from naranjo/: python code/bootstrap_intervals.py
"""

import json
import random
import statistics
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPLICATES = 5000
SEED = 4004


def read_jsonl(path):
    with (ROOT / path).open(encoding="utf-8") as source:
        return [json.loads(line) for line in source if line.strip()]


def bootstrap(rows, statistic, level=None):
    """Sample instance IDs with replacement, retaining every row per ID."""
    groups = defaultdict(list)
    for row in rows:
        if level is None or row["level"] == level:
            groups[row["instance_id"]].append(row)
    clusters = [groups[key] for key in sorted(groups)]
    if not clusters:
        raise ValueError("No instances for bootstrap")
    rng = random.Random(SEED)
    estimate = statistic([row for cluster in clusters for row in cluster])
    samples = []
    for _ in range(REPLICATES):
        sample = [row for _ in clusters for row in rng.choice(clusters)]
        samples.append(statistic(sample))
    samples.sort()
    return len(clusters), estimate, samples[125], samples[4875]


def median_field(field):
    return lambda rows: statistics.median(row[field] for row in rows)


def median_tokens(field):
    return lambda rows: statistics.median(
        sum(attempt.get("llm", {}).get(field, 0) or 0 for attempt in row["attempts"])
        for row in rows
    )


def quality(rows, reference, ratio=False):
    accepted = [row for row in rows if row["status"] == "ok" and row["plan"]["actions"]]
    if not accepted:
        raise ValueError("No accepted plan in bootstrap sample")
    values = []
    for row in accepted:
        length = len(row["plan"]["actions"])
        optimum = reference[row["instance_id"]]["optimal_length"]
        values.append(length / optimum if ratio else int(length == optimum))
    return statistics.mean(values)


def main():
    hybrid = read_jsonl("results/hybrid.jsonl")
    direct = read_jsonl("results/direct-final-evaluated.jsonl")
    classical = read_jsonl("results/classical-pddl-evaluated.jsonl")
    with (ROOT / "data/reference_plans.json").open(encoding="utf-8") as source:
        reference = json.load(source)
    metrics = [
        ("hybrid-time-all", hybrid, None, median_field("generation_seconds")),
        ("hybrid-prompt-all", hybrid, None, median_tokens("prompt_eval_count")),
        ("hybrid-output-all", hybrid, None, median_tokens("eval_count")),
        ("hybrid-time-level7", hybrid, 7, median_field("generation_seconds")),
        ("direct-time-level7", direct, 7, median_field("generation_seconds")),
        ("direct-output-level7", direct, 7, median_field("eval_count")),
        ("classical-expanded-level7", classical, 7, median_field("expanded")),
        ("hybrid-optimal-among-accepted", hybrid, None, lambda rows: quality(rows, reference)),
        ("hybrid-length-ratio-among-accepted", hybrid, None, lambda rows: quality(rows, reference, ratio=True)),
    ]
    for name, rows, level, statistic in metrics:
        count, estimate, lower, upper = bootstrap(rows, statistic, level)
        print(f"{name}: instances={count} estimate={estimate:.10g} lower={lower:.10g} upper={upper:.10g}")


if __name__ == "__main__":
    main()
