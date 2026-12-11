"""Summaries, significance tests and tables from the raw CSVs."""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu

RES = Path(__file__).resolve().parent.parent / "results"
FLOOR = 1e-12  # errors below this are indistinguishable from zero in float64
BASE = {"continuous": ["RandomSearch", "HillClimb-R"], "tsp": ["RandomSearch", "NN+2opt"]}
METAS = {"continuous": ["GA", "SA", "PSO", "ABC"], "tsp": ["GA", "SA", "ACO", "ABC"]}


def holm(p):
    p = np.asarray(p, float)
    order = np.argsort(p)
    adj = np.maximum.accumulate((len(p) - np.arange(len(p))) * p[order])
    out = np.empty_like(p)
    out[order] = np.minimum(adj, 1.0)
    return out


def a12(a, b):
    """P(a run of A beats a run of B), minimisation; ties count one half."""
    d = a[:, None] - b[None, :]
    return float(((d < 0) + 0.5 * (d == 0)).mean())


def load(suite):
    df = pd.read_csv(RES / f"{suite}_final.csv")
    if suite.startswith("tsp"):
        df["metric"] = df.gap_pct.where(df.gap_pct > 1e-7, 0.0)
    else:
        df["metric"] = df.best_f.clip(lower=FLOOR)
    return df


def summarise(df, suite):
    rows = []
    for key, g in df.groupby(["problem", "dim", "algorithm"]):
        x = g.metric
        row = dict(zip(["problem", "dim", "algorithm"], key), n_seeds=len(g),
                   cap=int(g.cap.iloc[0]), evals_min=int(g.evals_used.min()),
                   evals_max=int(g.evals_used.max()), median=x.median(),
                   q25=x.quantile(.25), q75=x.quantile(.75), mean=x.mean(),
                   std=x.std(ddof=1), wall_s_median=g.wall_s.median())
        if suite == "tsp":
            row["optimal_runs"] = int((x == 0).sum())
            for tag in ("5pct", "1pct", "opt"):
                e = g[f"evals_to_{tag}"].fillna(np.inf)
                row[f"reached_{tag}"] = int(np.isfinite(e).sum())
                row[f"median_evals_to_{tag}"] = float(np.median(e))
        rows.append(row)
    return pd.DataFrame(rows)


def compare(df, pairs):
    rows = []
    for (prob, dim), g in df.groupby(["problem", "dim"]):
        by = {a: s.metric.to_numpy() for a, s in g.groupby("algorithm")}
        for a, b in pairs:
            x, y = by[a], by[b]
            p = 1.0 if np.ptp(np.r_[x, y]) == 0 else mannwhitneyu(x, y).pvalue
            rows.append(dict(problem=prob, dim=dim, A=a, B=b, median_A=np.median(x),
                             median_B=np.median(y), A12=a12(x, y), p=p))
    out = pd.DataFrame(rows)
    out["p_holm"] = holm(out.p)
    out["verdict"] = np.where(out.p_holm >= .05, "no sig. difference",
                              np.where(out.A12 > .5, "A better", "A worse"))
    return out


def fmt(v, suite):
    if suite == "tsp":
        return f"{v:.2f}"
    return "≤1e-12" if v <= FLOOR else f"{v:.2e}" if (v < 0.01 or v >= 1000) else f"{v:.3g}"


def md_table(df):
    head = "| " + " | ".join(map(str, df.columns)) + " |"
    sep = "|" + "---|" * len(df.columns)
    body = ["| " + " | ".join(map(str, r)) + " |" for r in df.itertuples(index=False)]
    return "\n".join([head, sep, *body])


def wide(summary, suite, funcs=None, stat="iqr"):
    s = summary if funcs is None else summary[summary.problem.isin(funcs)]
    if stat == "iqr":
        cell = s.apply(lambda r: f"{fmt(r['median'], suite)} [{fmt(r.q25, suite)}, "
                                 f"{fmt(r.q75, suite)}]", axis=1)
    else:
        cell = s.apply(lambda r: f"{fmt(r['mean'], suite)} ± {fmt(r['std'], suite)}", axis=1)
    s = s.assign(cell=cell, instance=s.apply(
        lambda r: f"TSP-{r.dim}" if suite == "tsp" else f"{r.problem} D={r.dim}", axis=1))
    order = BASE[suite] + METAS[suite]
    t = s[s.algorithm.isin(order)].pivot(index="instance", columns="algorithm", values="cell")
    inst = s.sort_values(["problem", "dim"]).instance.unique()
    return t.loc[inst, order].reset_index()


def ranks(summary, suite, funcs=None):
    s = summary[summary.algorithm.isin(BASE[suite] + METAS[suite])]
    if funcs:
        s = s[s.problem.isin(funcs)]
    s = s.assign(rank=s.groupby(["problem", "dim"])["median"].rank(method="average"))
    t = s.pivot_table(index="algorithm", columns=["problem", "dim"], values="rank")
    t.columns = [f"TSP-{d}" if suite == "tsp" else f"{p[:5]}{d}" for p, d in t.columns]
    t["mean rank"] = t.mean(axis=1)
    return t.sort_values("mean rank").round(2).reset_index()


def anova(h):
    """Balanced 3-factor decomposition of log10(error); returns eta squared."""
    factors = ["w", "c1", "swarm"]
    rows = []
    for prob, g in h.groupby("problem"):
        y = np.log10(g.metric)
        total = ((y - y.mean()) ** 2).sum()
        ss = {}
        for term in (("w",), ("c1",), ("swarm",), ("w", "c1"), ("w", "swarm"),
                     ("c1", "swarm"), tuple(factors)):
            m = y.groupby([g[f] for f in term]).transform("mean")
            between = ((m - y.mean()) ** 2).sum()
            lower = sum(v for k, v in ss.items() if set(k) < set(term))
            ss[term] = between - lower
        for term, v in ss.items():
            rows.append(dict(problem=prob, term=" x ".join(term).replace("c1", "c"),
                             eta_sq=v / total))
        rows.append(dict(problem=prob, term="seed (residual)",
                         eta_sq=1 - sum(ss.values()) / total))
    return pd.DataFrame(rows)


def main():
    out = ["# Generated tables (do not edit by hand)\n"]
    add = lambda title, t: out.append(f"\n## {title}\n\n{md_table(t)}\n")

    for suite in ("continuous", "tsp"):
        df = load(suite)
        assert (df.evals_used == df.cap).all()
        summ = summarise(df, suite)
        summ.to_csv(RES / f"summary_{suite}.csv", index=False)
        pairs = [(m, b) for b in BASE[suite] for m in METAS[suite]]
        main_df = df[df.problem != "rastrigin_rot"]
        st = compare(main_df, pairs)
        st.to_csv(RES / f"stats_{suite}_vs_baselines.csv", index=False)
        funcs = ["rastrigin", "rosenbrock"] if suite == "continuous" else None
        label = "final error f - f*" if suite == "continuous" else "final gap to optimum (%)"
        add(f"{suite}: {label}, median [IQR], 20 seeds", wide(summ, suite, funcs))
        add(f"{suite}: {label}, mean ± std", wide(summ, suite, funcs, "std"))
        add(f"{suite}: rank by median (1 = best)", ranks(summ, suite, funcs))
        t = st.assign(A12=st.A12.round(3), p_holm=st.p_holm.map("{:.1e}".format),
                      median_A=st.median_A.map(lambda v: fmt(v, suite)),
                      median_B=st.median_B.map(lambda v: fmt(v, suite))).drop(columns="p")
        add(f"{suite}: Mann-Whitney U vs baselines (Holm-corrected)", t)

    df = load("tsp")
    summ = summarise(df, "tsp")
    tr = pd.read_csv(RES / "tsp_traces.csv").merge(
        pd.read_csv(RES / "tsp_instances.csv")[["n", "optimum"]], left_on="dim", right_on="n")
    tr["gap"] = (100 * (tr.best_f / tr.optimum - 1)).clip(lower=0)
    rows = []
    for n, g in tr[tr.algorithm.isin(BASE["tsp"] + METAS["tsp"])].groupby("dim"):
        for frac in (0.01, 0.1, 0.5, 1.0):
            cut = g[g.evals <= frac * g.evals.max() + 1]
            last = cut[cut.evals == cut.evals.max()]
            med = last.groupby("algorithm").gap.median()
            rows.append(dict(n=n, evals=int(cut.evals.max()),
                             **{a: round(med[a], 2) for a in BASE["tsp"] + METAS["tsp"]}))
    any_time = pd.DataFrame(rows)
    any_time.to_csv(RES / "summary_tsp_anytime.csv", index=False)
    add("tsp: median gap % after a given number of evaluations (same run, cap unchanged)",
        any_time)
    hit = df.assign(e=df.evals_to_opt.fillna(np.inf))
    rows = []
    for n, g in hit.groupby("dim"):
        by = {a: s.e.to_numpy() for a, s in g.groupby("algorithm")}
        for a, b in [("ACO", "NN+2opt"), ("ACO", "ABC"), ("SA", "NN+2opt"), ("ABC", "NN+2opt")]:
            # unreached runs are tied at a value above every cap (rank test)
            x, y = (np.nan_to_num(by[k], posinf=1e12) for k in (a, b))
            rows.append(dict(n=n, A=a, B=b, median_A=np.median(by[a]),
                             median_B=np.median(by[b]), A12=a12(x, y),
                             p=mannwhitneyu(x, y).pvalue))
    speed = pd.DataFrame(rows)
    speed["p_holm"] = holm(speed.p)
    speed.to_csv(RES / "stats_tsp_evals_to_optimum.csv", index=False)
    add("tsp: evaluations to reach the optimum (A12 > .5 means A is faster)",
        speed.round(5))
    add("tsp: speed and success (median evals; inf = most runs never got there)",
        summ[["dim", "algorithm", "optimal_runs", "reached_1pct", "reached_5pct",
              "median_evals_to_5pct", "median_evals_to_opt", "wall_s_median"]])
    abl = ["ACO", "ACO-noPheromone", "ACO-noHeuristic", "RandomSearch"]
    add("ACO ablation: gap %", summ[summ.algorithm.isin(abl)]
        [["dim", "algorithm", "median", "q25", "q75", "mean", "std"]].round(2))
    st = compare(df, [("ACO", "ACO-noPheromone"), ("ACO", "ACO-noHeuristic"),
                      ("ACO", "ABC"), ("SA", "ABC"), ("SA", "NN+2opt")])
    st.to_csv(RES / "stats_tsp_extra.csv", index=False)
    add("tsp: extra pairwise tests", st.round(5))

    df = load("continuous")
    summ = summarise(df, "continuous")
    m = summ.pivot_table(index=["algorithm", "dim"], columns="problem", values="median")
    sep = m[["rastrigin", "rastrigin_rot"]].reset_index()
    sep["rotated/original"] = sep.rastrigin_rot / sep.rastrigin
    sep.to_csv(RES / "summary_separability.csv", index=False)
    add("separability diagnostic (median error)", sep.assign(
        rastrigin=sep.rastrigin.map(lambda v: fmt(v, "c")),
        rastrigin_rot=sep.rastrigin_rot.map(lambda v: fmt(v, "c")),
        **{"rotated/original": sep["rotated/original"].map("{:.3g}".format)}))
    add("continuous: median wall-clock seconds per run",
        summ.groupby(["algorithm", "dim"]).wall_s_median.mean().unstack().round(2).reset_index())

    h = load("hparam_pso")
    assert (h.evals_used == h.cap).all()
    tab = h.groupby(["problem", "swarm", "w", "c1"]).metric.agg(
        median="median", q25=lambda s: s.quantile(.25), q75=lambda s: s.quantile(.75),
        mean="mean", std="std").reset_index().rename(columns={"c1": "c"})
    tab.to_csv(RES / "hparam_pso_table.csv", index=False)
    for prob, g in tab.groupby("problem"):
        g = g.assign(cell=g["median"].map(lambda v: fmt(v, "c")))
        add(f"PSO grid, {prob} D=10: median error over 5 tuning seeds",
            g.pivot(index=["swarm", "w"], columns="c", values="cell").reset_index()
             .rename(columns=lambda c: f"c={c}" if isinstance(c, float) else c))
        best = g.sort_values("median").head(5)[["swarm", "w", "c", "cell"]]
        add(f"PSO grid, {prob}: five best configurations", best)
    an = anova(h)
    an.to_csv(RES / "hparam_pso_anova.csv", index=False)
    add("PSO grid: share of variance in log10(error) explained",
        an.pivot(index="term", columns="problem", values="eta_sq").round(3).reset_index())

    t = load("pso_tuned")
    base = df[(df.algorithm == "PSO") & (df.problem != "rastrigin_rot")]
    both = pd.concat([base.assign(algorithm="PSO-default"),
                      t.assign(algorithm="PSO-tuned")])
    st = compare(both, [("PSO-tuned", "PSO-default")])
    cfg = t.groupby("problem")[["w", "c1", "swarm"]].first()
    st = st.join(cfg, on="problem")
    st.to_csv(RES / "stats_pso_tuned.csv", index=False)
    add("PSO tuned (grid winner at D=10) vs default, 20 evaluation seeds", st.assign(
        median_A=st.median_A.map(lambda v: fmt(v, "c")),
        median_B=st.median_B.map(lambda v: fmt(v, "c"))).round(5))
    ph = load("posthoc")
    assert (ph.evals_used == ph.cap).all()
    both = pd.concat([df, ph])
    both_s = summarise(both, "continuous")
    keep = ["HillClimb-R", "HC-coord", "SA", "SA-target0.2", "ABC", "GA", "PSO"]
    t = both_s[both_s.algorithm.isin(keep)].pivot(
        index=["problem", "dim"], columns="algorithm", values="median")[keep]
    add("POST-HOC checks: median error", t.map(lambda v: fmt(v, "c")).reset_index())
    st = compare(both, [("SA-target0.2", "SA"), ("SA-target0.2", "RandomSearch"),
                        ("HC-coord", "HillClimb-R"), ("ABC", "HC-coord"),
                        ("GA", "HC-coord"), ("PSO", "HC-coord")])
    st.to_csv(RES / "stats_posthoc.csv", index=False)
    add("POST-HOC tests", st.assign(
        median_A=st.median_A.map(lambda v: fmt(v, "c")),
        median_B=st.median_B.map(lambda v: fmt(v, "c"))).round(5))

    r = load("tsp_robust")
    assert (r.evals_used == r.cap).all()
    per = r.groupby(["dim", "problem", "algorithm"]).metric.median().reset_index()
    per["rank"] = per.groupby(["dim", "problem"]).metric.rank()
    rob = per.groupby(["dim", "algorithm"]).agg(
        mean_of_instance_medians=("metric", "mean"), worst_instance=("metric", "max"),
        mean_rank=("rank", "mean")).reset_index()
    rob["optimal_runs_of_50"] = r.assign(o=r.metric == 0).groupby(
        ["dim", "algorithm"]).o.sum().to_numpy()
    rob.to_csv(RES / "summary_tsp_robust.csv", index=False)
    add("TSP robustness: 5 additional instances per size, 10 seeds", rob.round(2))
    m = per.pivot(index=["dim", "problem"], columns="algorithm", values="metric")
    wtl = []
    for a, b in [("ACO", "NN+2opt"), ("SA", "NN+2opt"), ("ABC", "NN+2opt"),
                 ("ACO", "ABC")]:
        for n, g in m.groupby("dim"):
            d = (g[a] - g[b]).round(9)
            wtl.append(dict(A=a, B=b, n=n, A_wins=int((d < 0).sum()),
                            ties=int((d == 0).sum()), A_losses=int((d > 0).sum())))
    wtl = pd.DataFrame(wtl)
    wtl.to_csv(RES / "summary_tsp_robust_wins.csv", index=False)
    add("TSP robustness: per-instance median, wins / ties / losses over 5 instances", wtl)
    (RES / "tables.md").write_text("\n".join(out))
    print("\n".join(out))


if __name__ == "__main__":
    main()
