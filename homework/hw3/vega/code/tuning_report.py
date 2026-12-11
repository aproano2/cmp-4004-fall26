"""Tables and figures for the SA hyperparameter study and the LLM-tuner arm.

Run from homework/hw3/naranjo, after sa_tuning.py and llm_tuner.py:

    python code/tuning_report.py

Writes:
    results/hparam_sa_summary.csv   median [Q1, Q3] per (problem, temperature, step)
    results/tuning_summary.md       study tables, variance shares, tuner comparison, LLM cost
    fig/hparam_heatmap_sa.png       median final value over the temperature x step grid
    fig/tuning_curves.png           best tuning score vs configurations tried, per tuner
    fig/llm_proposals.png           where each tuner looked, on top of the grid landscape
"""
import argparse
import csv
import re
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

import config  # noqa: E402
from plots import PROBLEM_TITLE  # noqa: E402  (also applies the shared rcParams)
from sa_tuning import problem_name  # noqa: E402

TUNER_STYLE = {
    "llm":    dict(label=f"LLM tuner ({config.LLM_MODEL})", color="#257de0", ls="-"),
    "random": dict(label="Random search (log-uniform)", color="#8c8c8c", ls="--"),
    "grid":   dict(label="Grid search (4 x 3)", color="#2b2b2b", ls="-."),
}
TEST_ORDER = ("default", "llm_zero_shot", "llm", "random", "grid", "full_grid")
TEST_LABEL = {"default": "Default SA (T=1, step=0.1)", "llm_zero_shot": "LLM, first answer only",
              "llm": "LLM tuner (12 configs)", "random": "Random search (12 configs)",
              "grid": "Grid search (12 configs)", "full_grid": "Full 7 x 6 grid (42 configs)"}


def read(path):
    with path.open(newline="") as file:
        return list(csv.DictReader(file))


def q(values):
    return np.percentile(values, [25, 50, 75])


def g(x):
    return f"{x:.3g}"


# ---------------------------------------------------------------- hyperparameter study
def hparam_tables(rows):
    """{(problem, size): {(T, step): [finals]}}"""
    data = defaultdict(lambda: defaultdict(list))
    for r in rows:
        data[(r["problem"], int(r["size"]))][(float(r["temperature"]), float(r["step"]))].append(
            float(r["final_best"]))
    return data


def variance_shares(cells):
    """Two-way ANOVA with replication on log10(final): share of total sum of squares."""
    temps, steps = config.HPARAM_TEMPERATURES, config.HPARAM_STEPS
    y = np.array([[np.log10(np.maximum(cells[(t, s)], 1e-300)) for s in steps] for t in temps])
    grand = y.mean()
    n_s, n_r = len(steps), y.shape[2]
    ss_total = ((y - grand) ** 2).sum()
    ss_t = n_s * n_r * ((y.mean(axis=(1, 2)) - grand) ** 2).sum()
    ss_s = len(temps) * n_r * ((y.mean(axis=(0, 2)) - grand) ** 2).sum()
    ss_err = ((y - y.mean(axis=2, keepdims=True)) ** 2).sum()
    ss_int = ss_total - ss_t - ss_s - ss_err
    return {k: v / ss_total for k, v in
            dict(temperature=ss_t, step=ss_s, interaction=ss_int, seed_noise=ss_err).items()}


def heatmap(data, out):
    temps, steps = config.HPARAM_TEMPERATURES, config.HPARAM_STEPS
    fig, axes = plt.subplots(1, len(data), figsize=(4.1 * len(data), 3.9), constrained_layout=True)
    for ax, ((problem, size), cells) in zip(np.atleast_1d(axes), data.items()):
        med = np.array([[np.median(cells[(t, s)]) for s in steps] for t in temps])
        logm = np.log10(med)
        im = ax.imshow(logm, cmap="Blues", aspect="auto", origin="lower")
        best = np.unravel_index(np.argmin(med), med.shape)
        lo, hi = logm.min(), logm.max()
        for i in range(len(temps)):
            for j in range(len(steps)):
                dark = (logm[i, j] - lo) / (hi - lo + 1e-12) > 0.55
                ax.text(j, i, g(med[i, j]), ha="center", va="center", fontsize=6.5,
                        color="white" if dark else "#222222",
                        fontweight="bold" if (i, j) == best else "normal")
        d = (temps.index(1.0), steps.index(0.1))
        ax.add_patch(plt.Rectangle((d[1] - 0.5, d[0] - 0.5), 1, 1, fill=False,
                                   ec="#f47230", lw=1.8))
        ax.add_patch(plt.Rectangle((best[1] - 0.5, best[0] - 0.5), 1, 1, fill=False,
                                   ec="#222222", lw=1.8, ls="--"))
        ax.set_xticks(range(len(steps)), [g(s) for s in steps])
        ax.set_yticks(range(len(temps)), [g(t) for t in temps])
        ax.set_xlabel("step (σ / variable range)")
        ax.set_ylabel("initial temperature T₀")
        ax.grid(False)
        unit = "tour length" if problem == "tsp" else "final value"
        ax.set_title(f"{PROBLEM_TITLE[problem]} {'n' if problem == 'tsp' else 'D'} = {size}"
                     f"\nmedian {unit}, 5 tuning seeds", fontsize=9)
        cb = fig.colorbar(im, ax=ax, shrink=0.85)
        cb.set_label("log₁₀ median (lower is better)")
    fig.suptitle("SA hyperparameter grid. Orange box: default (T₀=1, step=0.1). "
                 "Dashed box: best cell.", fontsize=9)
    path = out / "hparam_heatmap_sa.png"
    fig.savefig(path)
    plt.close(fig)
    return path


# ---------------------------------------------------------------- tuners
def tuning_curves(history, refs, out):
    problems = list(dict.fromkeys((r["problem"], int(r["size"])) for r in history))
    fig, axes = plt.subplots(1, len(problems), figsize=(4.1 * len(problems), 3.4),
                             constrained_layout=True)
    for ax, key in zip(np.atleast_1d(axes), problems):
        for tuner, st in TUNER_STYLE.items():
            reps = defaultdict(list)
            for r in history:
                if (r["problem"], int(r["size"])) == key and r["tuner"] == tuner:
                    reps[int(r["repeat"])].append(float(r["best_score_so_far"]))
            if not reps:
                continue
            m = np.array(list(reps.values()))
            x = np.arange(1, m.shape[1] + 1)
            q1, med, q3 = np.percentile(m, [25, 50, 75], axis=0)
            ax.plot(x, med, color=st["color"], ls=st["ls"], lw=2, label=st["label"])
            if len(reps) > 1:
                ax.fill_between(x, q1, q3, color=st["color"], alpha=0.15, linewidth=0)
        for name, ls in (("default", ":"), ("full_grid", (0, (1, 3)))):
            if name in refs.get(key, {}):
                ax.axhline(refs[key][name], color="#555555", ls=ls, lw=1)
                ax.annotate(TEST_LABEL[name].split(" (")[0], (1, refs[key][name]),
                            textcoords="offset points", xytext=(2, 3), fontsize=7,
                            color="#555555")
        ax.set_yscale("log")
        ax.set_xlabel("configurations evaluated (5 full SA runs each)")
        ax.set_ylabel("best median score so far")
        ax.set_title(f"{PROBLEM_TITLE[key[0]]} {'n' if key[0] == 'tsp' else 'D'} = {key[1]}",
                     fontsize=9)
    handles, labels = np.atleast_1d(axes)[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside upper center", ncol=3)
    path = out / "tuning_curves.png"
    fig.savefig(path)
    plt.close(fig)
    return path


def proposals(hdata, history, out):
    temps, steps = config.HPARAM_TEMPERATURES, config.HPARAM_STEPS
    fig, axes = plt.subplots(1, len(hdata), figsize=(4.1 * len(hdata), 3.7), constrained_layout=True)
    for ax, ((problem, size), cells) in zip(np.atleast_1d(axes), hdata.items()):
        med = np.array([[np.median(cells[(t, s)]) for s in steps] for t in temps])
        # Background: the grid landscape, drawn in log-parameter space.
        ls, lt = np.log10(steps), np.log10(temps)
        ax.pcolormesh(edges(ls), edges(lt), np.log10(med), cmap="Greys", alpha=0.55, shading="flat")
        for tuner, marker, size_pt in (("random", "x", 18), ("llm", "o", 26)):
            pts = [(float(r["step"]), float(r["temperature"])) for r in history
                   if r["problem"] == problem and int(r["size"]) == size and r["tuner"] == tuner]
            if pts:
                s, t = np.log10(np.array(pts)).T
                st = TUNER_STYLE[tuner]
                ax.scatter(s, t, marker=marker, s=size_pt, color=st["color"], linewidths=1.2,
                           edgecolors="white" if marker == "o" else None, label=st["label"],
                           zorder=3)
        ax.scatter([np.log10(0.1)], [0], marker="s", s=40, facecolors="none",
                   edgecolors="#f47230", linewidths=1.6, label="Default (T₀=1, step=0.1)", zorder=4)
        ax.set_xlabel("log₁₀ step")
        ax.set_ylabel("log₁₀ initial temperature")
        ax.grid(False)
        ax.set_title(f"{PROBLEM_TITLE[problem]} {'n' if problem == 'tsp' else 'D'} = {size}"
                     " (darker = worse)", fontsize=9)
    handles, labels = np.atleast_1d(axes)[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside upper center", ncol=3)
    path = out / "llm_proposals.png"
    fig.savefig(path)
    plt.close(fig)
    return path


def edges(centres):
    mids = (centres[1:] + centres[:-1]) / 2
    return np.concatenate([[2 * centres[0] - mids[0]], mids, [2 * centres[-1] - mids[-1]]])


INCREASE = re.compile(r"increas|larger|higher|bigger|raise", re.I)
DECREASE = re.compile(r"decreas|smaller|lower|reduc|finer", re.I)


def reason_consistency(calls):
    """Count whether each stated direction ('increase step') matches the actual change."""
    out = defaultdict(int)
    rows = sorted((r for r in calls if r["status"] != "parse_error"),
                  key=lambda r: (r["problem"], int(r["repeat"]), int(r["iteration"])))
    for prev, r in zip(rows, rows[1:]):
        if (prev["problem"], prev["repeat"]) != (r["problem"], r["repeat"]):
            continue
        for p in ("step", "temperature"):
            m = re.search(r"[a-z ]{0,40}" + p[:4], r["reason"].lower())
            if not m:
                continue
            up, down = INCREASE.search(m.group(0)), DECREASE.search(m.group(0))
            if bool(up) == bool(down):
                continue
            a, b = float(prev[p]), float(r[p])
            did = "same" if np.isclose(a, b) else ("inc" if b > a else "dec")
            said = "inc" if up else "dec"
            out[(p, "match" if said == did else "unchanged" if did == "same" else "contradict")] += 1
    return out


def tsp_best_known(results, test):
    """Best tour any method found per instance (main study + every tuning test run)."""
    best = {}
    path = results / "tsp_n30_final.csv"
    rows = (read(path) if path.exists() else []) + [r for r in test if r["problem"] == "tsp"]
    for r in rows:
        i = int(r["instance_seed"])
        best[i] = min(best.get(i, np.inf), float(r["final_best"]))
    return best


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--results", type=Path, default=Path("results"))
    parser.add_argument("--fig", type=Path, default=Path("fig"))
    args = parser.parse_args()
    args.fig.mkdir(parents=True, exist_ok=True)
    md = ["# SA hyperparameter study and LLM-tuner arm", ""]

    # --- Part 2: hyperparameter study
    hdata = hparam_tables(read(args.results / "hparam_sa_runs.csv"))
    summary_rows = []
    md += ["## Hyperparameter study (SA, 7 temperatures x 6 steps, 5 tuning seeds)", "",
           "Share of the variance of log10(final value) explained by each factor "
           "(two-way ANOVA with replication).", "",
           "| Problem | Temperature | Step | Interaction | Seed noise | Best cell (T0, step) "
           "-> median | Default (1, 0.1) -> median |", "|---|---|---|---|---|---|---|"]
    for (problem, size), cells in hdata.items():
        for (t, s), finals in cells.items():
            q1, m, q3 = q(finals)
            summary_rows.append([problem, size, t, s, len(finals), m, q1, q3])
        v = variance_shares(cells)
        (bt, bs), bf = min(cells.items(), key=lambda kv: np.median(kv[1]))
        md.append(f"| {problem_name(problem, size)} | {v['temperature']:.0%} | {v['step']:.0%} | "
                  f"{v['interaction']:.0%} | {v['seed_noise']:.0%} | ({g(bt)}, {g(bs)}) -> "
                  f"{g(np.median(bf))} | {g(np.median(cells[(1.0, 0.1)]))} |")
    with (args.results / "hparam_sa_summary.csv").open("w", newline="") as file:
        w = csv.writer(file)
        w.writerow(["problem", "size", "temperature", "step", "runs", "median", "q1", "q3"])
        w.writerows(summary_rows)
    for (problem, size), cells in hdata.items():
        steps = config.HPARAM_STEPS
        md += ["", f"### {problem_name(problem, size)}: median final value (rows T0, columns step)",
               "", "| T0 \\ step | " + " | ".join(g(s) for s in steps) + " |",
               "|---|" + "---|" * len(steps)]
        for t in config.HPARAM_TEMPERATURES:
            md.append(f"| {g(t)} | " + " | ".join(g(np.median(cells[(t, s)])) for s in steps) + " |")
    heat = heatmap(hdata, args.fig)

    # --- Part 3: tuners
    hist_path = args.results / "tuning_history.csv"
    if not (hist_path.exists() and (args.results / "tuning_test.csv").exists()):
        (args.results / "tuning_summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
        print(f"wrote {heat}; no tuning_history.csv yet")
        return 0
    history = read(hist_path)
    test = read(args.results / "tuning_test.csv")
    calls = read(args.results / "tuning_llm_calls.csv")
    best_tour = tsp_best_known(args.results, test)

    def test_value(r):
        v = float(r["final_best"])
        return 100 * (v / best_tour[int(r["instance_seed"])] - 1) if r["problem"] == "tsp" else v

    per_rep = defaultdict(list)                     # (problem, size, tuner) -> [median per repeat]
    by_rep = defaultdict(list)
    for r in test:
        by_rep[(r["problem"], int(r["size"]), r["tuner"], int(r["repeat"]))].append(test_value(r))
    for (p, n, tuner, rep), vals in by_rep.items():
        per_rep[(p, n, tuner)].append(np.median(vals))

    refs = defaultdict(dict)                        # tuning-score references for the curves
    for (problem, size), cells in hdata.items():
        refs[(problem, size)]["default"] = float(np.median(cells[(1.0, 0.1)]))
        refs[(problem, size)]["full_grid"] = float(min(np.median(f) for f in cells.values()))

    md += ["", "## Tuners at equal budget (12 configurations x 5 SA runs each)", "",
           "Tuning score = median final value over the 5 tuning seeds of the best configuration "
           "found (median [min, max] over 5 tuner repeats; grid is deterministic). Test = that "
           "configuration re-run on the reported seeds 0-9 (TSP: x 10 instances, value = gap % "
           "to the best tour known for the instance); median of runs, then median [min, max] "
           "over repeats.", "",
           "| Problem | Tuner | Tuning score | Test | Chosen (T0, step), repeat 0 |",
           "|---|---|---|---|---|"]
    for problem, size in config.TUNING_PROBLEMS:
        for tuner in TEST_ORDER:
            vals = per_rep.get((problem, size, tuner))
            if not vals:
                continue
            final_scores = []
            source, field = (("llm", "score") if tuner == "llm_zero_shot"
                             else (tuner, "best_score_so_far"))
            for rep in {int(r["repeat"]) for r in history if r["tuner"] == source}:
                rows = [r for r in history if r["problem"] == problem and int(r["size"]) == size
                        and r["tuner"] == source and int(r["repeat"]) == rep]
                if rows:
                    final_scores.append(float((rows[0] if tuner == "llm_zero_shot"
                                               else rows[-1])[field]))
            tune = (f"{g(np.median(final_scores))} [{g(min(final_scores))}, {g(max(final_scores))}]"
                    if final_scores else "—")
            first = next(r for r in test if r["problem"] == problem and int(r["size"]) == size
                         and r["tuner"] == tuner)
            md.append(f"| {problem_name(problem, size)} | {TEST_LABEL[tuner]} | {tune} | "
                      f"{g(np.median(vals))} [{g(min(vals))}, {g(max(vals))}] | "
                      f"({g(float(first['temperature']))}, {g(float(first['step']))}) |")

    # LLM reliability and cost
    statuses = defaultdict(lambda: defaultdict(int))
    for r in history:
        if r["tuner"] == "llm":
            statuses[(r["problem"], int(r["size"]))][r["status"]] += 1
    sa_secs = defaultdict(float)
    for r in history:
        sa_secs[(r["problem"], int(r["size"]), r["tuner"])] += float(r["sa_seconds"])
    md += ["", "## LLM reliability and cost", "",
           "Proposal status per configuration slot: ok, clipped (out of range, clipped to the box), "
           "duplicate (already tried, as proposed), fallback (two unusable answers, slot spent on a random "
           "configuration). Parse errors count every unusable answer, including retried ones.", "",
           "| Problem | Slots | ok | clipped | duplicate | fallback | Distinct configs per repeat | "
           "Calls | Parse errors | Tokens in | Tokens out | LLM wall s | SA s (LLM tuner) | SA s (random) |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    tot = defaultdict(float)
    for problem, size in config.TUNING_PROBLEMS:
        c = [r for r in calls if r["problem"] == problem and int(r["size"]) == size]
        st = statuses[(problem, size)]
        tin = sum(float(r["tokens_in"] or 0) for r in c)
        tout = sum(float(r["tokens_out"] or 0) for r in c)
        secs = sum(float(r["wall_seconds"] or 0) for r in c)
        errs = sum(r["status"] == "parse_error" for r in c)
        distinct = defaultdict(set)
        for r in history:
            if r["tuner"] == "llm" and r["problem"] == problem and int(r["size"]) == size:
                distinct[r["repeat"]].add((r["temperature"], r["step"]))
        n_distinct = sorted(len(v) for v in distinct.values())
        ollama = sum(float(r["llm_seconds"] or 0) for r in c)
        for k, v in dict(calls=len(c), errs=errs, tin=tin, tout=tout, secs=secs,
                         ollama=ollama).items():
            tot[k] += v
        md.append(f"| {problem_name(problem, size)} | {sum(st.values())} | {st['ok']} | "
                  f"{st['clipped']} | {st['duplicate']} | {st['fallback']} | "
                  f"{', '.join(map(str, n_distinct))} of {config.TUNER_CONFIGS} | {len(c)} | {errs} | "
                  f"{tin:.0f} | {tout:.0f} | {secs:.0f} | "
                  f"{sa_secs[(problem, size, 'llm')]:.0f} | {sa_secs[(problem, size, 'random')]:.0f} |")
    if tot["calls"]:
        md += ["", f"Total: {tot['calls']:.0f} calls, {tot['errs']:.0f} parse errors "
               f"({tot['errs'] / tot['calls']:.1%}), {tot['tin']:.0f} input + {tot['tout']:.0f} "
               f"output tokens, {tot['secs'] / 60:.1f} min of model wall-clock "
               f"({tot['secs'] / tot['calls']:.1f} s per call, CPU, {config.LLM_MODEL}; "
               f"Ollama's own timer reports {tot['ollama'] / 60:.1f} min, the rest is client and "
               f"HTTP overhead)."]

    md += ["", "## Do the model's reasons describe its proposals?", "",
           "Keyword heuristic: in each reason, the words just before 'step' / 'temp' are read as "
           "'increase' or 'decrease'; that claim is compared with the actual change from the "
           "same repeat's previous proposal.", "",
           "| Parameter | Claim matches change | Claim contradicts change | Claimed a change, value unchanged |",
           "|---|---|---|---|"]
    consistency = reason_consistency(calls)
    for p in ("step", "temperature"):
        md.append(f"| {p} | {consistency[(p, 'match')]} | {consistency[(p, 'contradict')]} | "
                  f"{consistency[(p, 'unchanged')]} |")
    usable = [r for r in calls if r["status"] != "parse_error"]
    if usable:
        decades = sum(np.isclose(np.log10(float(r["temperature"])),
                                 round(np.log10(float(r["temperature"])))) for r in usable)
        top = max(set(r["temperature"] for r in usable),
                  key=lambda t: sum(r["temperature"] == t for r in usable))
        md += ["", f"{decades / len(usable):.0%} of the {len(usable)} usable answers propose a "
               f"temperature that is an exact power of ten; the most common value, T0 = {g(float(top))}, "
               f"appears in {sum(r['temperature'] == top for r in usable) / len(usable):.0%} of them."]

    # Sanity check: the default configuration on test seeds must reproduce the main study's SA.
    main_final = {"rastrigin": "rastrigin_d10_final.csv", "rosenbrock": "rosenbrock_d10_final.csv",
                  "tsp": "tsp_n30_final.csv"}
    md += ["", "## Check: default SA here vs SA in the main study (same seeds, must match)", ""]
    for problem, size in config.TUNING_PROBLEMS:
        path = args.results / main_final[problem]
        if not path.exists():
            continue
        main = sorted(float(r["final_best"]) for r in read(path) if r["method"] == "sa")
        here = sorted(float(r["final_best"]) for r in test
                      if r["problem"] == problem and r["tuner"] == "default")
        md.append(f"- {problem_name(problem, size)}: {'identical' if np.allclose(main, here) else 'DIFFERENT'}"
                  f" ({len(here)} runs)")

    (args.results / "tuning_summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    for p in (heat, tuning_curves(history, refs, args.fig), proposals(hdata, history, args.fig)):
        print(f"wrote {p}")
    print(f"wrote {args.results / 'tuning_summary.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
