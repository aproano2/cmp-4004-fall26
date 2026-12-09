"""Run arms over the benchmark and append rows to results/<arm>.csv (resumable).

Examples
  python code/run_benchmark.py --arm classical
  python code/run_benchmark.py --arm llm --seeds 0 1 2
  python code/run_benchmark.py --arm hybrid --seeds 0 1 2
  python code/run_benchmark.py --arm llm --style direct --levels L1 L3 --limit 4   # pilot
  LLM_BACKEND=replay python code/run_benchmark.py --arm all   # rebuild CSVs from .llm_cache only
"""
import argparse
import csv
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import arms  # noqa: E402
import llm  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def load(levels=None, limit=None):
    rows = [json.loads(x) for x in (ROOT / "data" / "instances.jsonl").read_text().splitlines()]
    if levels:
        rows = [p for p in rows if p["level"] in levels]
    if limit:
        by = {}
        for p in rows:
            by.setdefault(p["level"], []).append(p)
        rows = [p for ps in by.values() for p in ps[:limit]]
    return rows


def append(path, row):
    new = not path.exists()
    with path.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)


def done_keys(path):
    if not path.exists():
        return set()
    with path.open() as f:
        return {(r["id"], r["seed"], r.get("variant", "")) for r in csv.DictReader(f)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", choices=["classical", "llm", "hybrid", "all"], required=True)
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    ap.add_argument("--levels", nargs="+")
    ap.add_argument("--limit", type=int, help="instances per level (pilot runs)")
    ap.add_argument("--style", default="cot", choices=list(arms.PROMPTS))
    ap.add_argument("--hybrid", default="clue", choices=["clue", "whole"],
                    help="clue: LLM translates one fragment at a time (main); whole: whole puzzle at once")
    ap.add_argument("--noloc", action="store_true", help="also run the no-localisation ablation")
    ap.add_argument("--norepair", action="store_true", help="also run the no-tiling-repair ablation")
    ap.add_argument("--phrasing", default="seen", choices=["seen", "unseen"])
    ap.add_argument("--out", default="results")
    a = ap.parse_args()
    out = Path(a.out) if Path(a.out).is_absolute() else ROOT / a.out
    out.mkdir(exist_ok=True)
    puzzles = load(a.levels, a.limit)
    todo = ["classical", "llm", "hybrid"] if a.arm == "all" else [a.arm]
    meta = {"model": llm.MODEL, "backend": llm.BACKEND}
    for arm in todo:
        jobs = []
        if arm == "classical":
            for v, kw in [("mac_mrv", {}), ("no_ac3", {"use_ac3": False}),
                          ("no_ac3_no_mrv", {"use_ac3": False, "use_mrv": False})]:
                jobs += [(p, 0, v, lambda p, s, kw=kw: arms.run_classical(p, **kw)) for p in puzzles]
        elif arm == "llm":
            v = a.style + ("" if a.phrasing == "seen" else "_unseen")
            jobs = [(p, s, v, lambda p, s: arms.run_llm(p, s, style=a.style, phrasing=a.phrasing))
                    for s in a.seeds for p in puzzles]
        else:
            ph = a.phrasing
            tag = ("" if a.hybrid == "clue" else "_whole") + ("" if ph == "seen" else "_unseen")
            hfn = arms.run_hybrid_clue if a.hybrid == "clue" else arms.run_hybrid
            for s in a.seeds:
                for p in puzzles:
                    # loop first: the two round-1 ablations then replay its cached first calls
                    jobs += [
                        (p, s, "loop" + tag, lambda p, s, f=hfn: f(p, s, phrasing=ph)),
                        (p, s, "round1" + tag, lambda p, s, f=hfn: f(p, s, max_rounds=1, phrasing=ph)),
                        (p, s, "round1_nouniq" + tag, lambda p, s, f=hfn: f(
                            p, s, max_rounds=1, check_unique=False, phrasing=ph)),
                    ]
            if a.noloc:  # ablation: verifier rejects but does not localise -> resample all
                jobs += [(p, s, "loop_noloc" + tag, lambda p, s: arms.run_hybrid_clue(
                    p, s, phrasing=ph, localize=False)) for s in a.seeds for p in puzzles]
            if a.norepair:  # ablation: no classical tiling repair
                jobs += [(p, s, "loop_norepair" + tag, lambda p, s: arms.run_hybrid_clue(
                    p, s, phrasing=ph, repair=False)) for s in a.seeds for p in puzzles]
            tag = "" if ph == "seen" else "_unseen"
            # ablation "remove the LLM": hand-written regex parser + same solver (deterministic)
            jobs += [(p, 0, "regex" + tag, lambda p, s: arms.run_regex_hybrid(p, phrasing=ph)) for p in puzzles]
        path = out / f"{arm}.csv"
        done = done_keys(path)
        t0 = time.time()
        for i, (p, s, variant, job) in enumerate(jobs):
            if (p["id"], str(s), variant) in done:
                continue
            row = {"id": p["id"], "level": p["level"], "n": p["n"], "empty": sum(
                v == 0 for r in p["grid"] for v in r), "killer": bool(p["cages"]),
                "seed": s, "variant": variant, **meta}
            row.update(job(p, s))
            append(path, row)
            print(f"[{arm}] {i + 1}/{len(jobs)} {p['id']} s{s} {variant}: "
                  f"{'OK ' if row['correct'] else 'BAD'} {row['failure']} "
                  f"({row['seconds']:.1f}s, elapsed {time.time() - t0:.0f}s)", flush=True)


if __name__ == "__main__":
    main()
