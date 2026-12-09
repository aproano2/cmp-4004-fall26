"""Benchmark. Uso: python run.py dev | main | repro"""
import csv
import json
import sys

import arms
from ladder import ROOT, load_words

SEEDS = (1, 2, 3)


def load(name):
    return json.loads((ROOT / "data" / f"{name}.json").read_text())


def write(name, rows):
    (ROOT / "results").mkdir(exist_ok=True)
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with open(ROOT / "results" / f"{name}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fields)
        w.writeheader()
        w.writerows(rows)


def tag(inst, arm, seed, result):
    optimal = result["status"] == "ok" and len(result["path"].split()) - 1 == inst["distance"]
    return dict(id=inst["id"], distance=inst["distance"], arm=arm, seed=seed,
                success=int(result["status"] == "ok"), optimal=int(optimal), **result)


def main(mode):
    words, rows = load_words(), []
    if mode == "dev":
        for p in arms.PROMPTS:
            rows += [tag(i, p, 1, arms.llm_only(i["start"], i["goal"], words, 1, p)) for i in load("dev")]
        for p in arms.PROMPTS:
            print(p, sum(r["success"] for r in rows if r["arm"] == p), "/", len(load("dev")))
        write("dev_prompts", rows)
    elif mode == "repro":   # 8 instancias, 5 repeticiones con la MISMA semilla y sin caché
        for i in load("instances")[::13]:
            for rep in range(5):
                rows.append(tag(i, "llm", rep, arms.llm_only(i["start"], i["goal"], words, 1, use_cache=False)))
        write("repro", rows)
    else:
        runners = {"llm": arms.llm_only, "hybrid": arms.hybrid,
                   "ablation_random": arms.ablation_random, "ablation_hamming": arms.ablation_hamming}
        instances = load("instances")
        for n, i in enumerate(instances, 1):
            rows.append(tag(i, "classical", 0, arms.classical(i["start"], i["goal"], words)))
            for arm, fn in runners.items():
                rows += [tag(i, arm, s, fn(i["start"], i["goal"], words, seed=s)) for s in SEEDS]
            if n % 5 == 0 or n == len(instances):
                write("runs", rows)
                print(f"{n}/{len(instances)}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "main")
