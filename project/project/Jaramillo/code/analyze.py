"""Turn results/*.csv into the scorecard, summary tables and figures.

  python code/analyze.py            # reads results/, writes results/summary_*.csv,
                                    # results/scorecard.md and fig/*.png
Error bars: 95% percentile bootstrap over instances (2 000 resamples); for stochastic
arms each instance's score is first averaged over its seeds, so seeds are not
treated as independent instances.
"""
import argparse
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
LEVELS = ["L1", "L2", "L3", "L4", "K6", "K9"]
LEVEL_LABEL = {"L1": "4x4", "L2": "6x6", "L3": "9x9 fácil", "L4": "9x9 difícil",
               "K6": "Killer 6x6", "K9": "Killer 9x9"}
COLORS = {"Clásico": "#2b6cb0", "LLM": "#c05621", "Híbrido": "#2f855a"}
RNG = np.random.default_rng(0)


def boot_ci(per_instance, b=2000):
    x = np.asarray(per_instance, dtype=float)
    if len(x) == 0:
        return np.nan, np.nan, np.nan
    idx = RNG.integers(0, len(x), size=(b, len(x)))
    means = x[idx].mean(axis=1)
    return x.mean(), np.percentile(means, 2.5), np.percentile(means, 97.5)


def acc_table(df, label):
    rows = []
    for lvl in LEVELS + ["ALL"]:
        d = df if lvl == "ALL" else df[df.level == lvl]
        if d.empty:
            continue
        per = d.groupby("id").correct.mean()
        m, lo, hi = boot_ci(per.values)
        rows.append({"arm": label, "level": lvl, "instances": len(per), "runs": len(d),
                     "acc": m, "lo": lo, "hi": hi})
    return rows


def read(path):
    if not path.exists():
        return pd.DataFrame()
    d = pd.read_csv(path)
    d["correct"] = d.correct.astype(str).str.lower().eq("true")
    d["failure"] = d.failure.fillna("")
    return d


def failure_class(arm, f):
    """Map raw failure codes to the Duel scorecard taxonomy."""
    if f == "":
        return "correct"
    if f in ("malformed", "bad_json", "bad_schema") or f.startswith("parse_error"):
        return "malformed (detectable)"
    if f.startswith("backend_error") or f == "timeout":
        return "timeout / backend error"
    if f in ("unsat", "ambiguous", "no_solution"):
        return "refuses (verifier rejects)"
    if f == "silent_wrong_parse":
        return "wrong-but-confident (silent)"
    if f in ("unit_violation", "cage_violation", "changed_given", "out_of_range"):
        return "wrong-but-confident (caught by checker)"
    return f


def distinct_answers(d):
    return d.groupby("id").answer.nunique()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default=str(ROOT / "results"))
    ap.add_argument("--fig", default=str(ROOT / "fig"))
    ap.add_argument("--llm-variant", default="cot")
    a = ap.parse_args()
    res, fig = Path(a.results), Path(a.fig)
    fig.mkdir(exist_ok=True)

    cl = read(res / "classical.csv")
    ll = read(res / "llm.csv")
    hy = read(res / "hybrid.csv")
    arms = {
        "Clásico": cl[cl.variant == "mac_mrv"] if not cl.empty else cl,
        "LLM": ll[ll.variant == a.llm_variant] if not ll.empty else ll,
        "Híbrido": hy[hy.variant == "loop"] if not hy.empty else hy,
    }

    # ---------------- accuracy by level
    rows = []
    for k, d in arms.items():
        if not d.empty:
            rows += acc_table(d, k)
    acc = pd.DataFrame(rows)
    acc.to_csv(res / "summary_accuracy.csv", index=False)

    # fig 1: scaling plot (accuracy vs level)
    plt.figure(figsize=(8, 4.5))
    x = np.arange(len(LEVELS))
    for i, (k, _) in enumerate(arms.items()):
        s = acc[(acc.arm == k) & (acc.level.isin(LEVELS))].set_index("level").reindex(LEVELS)
        if s.acc.isna().all():
            continue
        plt.errorbar(x + (i - 1) * 0.08, s.acc * 100, yerr=[(s.acc - s.lo) * 100, (s.hi - s.acc) * 100],
                     marker="o", capsize=4, label=k, color=COLORS[k])
    plt.xticks(x, [LEVEL_LABEL[l] for l in LEVELS])
    plt.ylabel("% resueltos correctamente")
    plt.ylim(-5, 105)
    plt.title("Escalamiento: precisión por nivel de dificultad (IC 95%)")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(fig / "01_scaling_accuracy.png", dpi=150)
    plt.close()

    # fig 2: latency per level (median and p95), log scale
    plt.figure(figsize=(8, 4.5))
    for i, (k, d) in enumerate(arms.items()):
        if d.empty:
            continue
        g = d.groupby("level").seconds
        med = g.median().reindex(LEVELS)
        p95 = g.quantile(0.95).reindex(LEVELS)
        plt.plot(x, med, marker="o", color=COLORS[k], label=f"{k} (mediana)")
        plt.plot(x, p95, marker="x", ls="--", color=COLORS[k], alpha=0.6, label=f"{k} (p95)")
    plt.yscale("log")
    plt.xticks(x, [LEVEL_LABEL[l] for l in LEVELS])
    plt.ylabel("segundos por instancia (log)")
    plt.title("Latencia por nivel")
    plt.legend(fontsize=8, ncol=3)
    plt.grid(alpha=0.3, which="both")
    plt.tight_layout()
    plt.savefig(fig / "02_latency.png", dpi=150)
    plt.close()

    # fig 3: classical cost (search nodes) for the solver ablation
    if not cl.empty:
        plt.figure(figsize=(8, 4.5))
        names = {"mac_mrv": "AC-3/MAC + MRV", "no_ac3": "solo forward checking + MRV",
                 "no_ac3_no_mrv": "forward checking, orden fijo"}
        for v, lab in names.items():
            d = cl[cl.variant == v]
            g = d.groupby("level").nodes
            plt.plot(x, g.median().reindex(LEVELS) + 1, marker="o", label=f"{lab} (mediana)")
            plt.fill_between(x, g.quantile(0.25).reindex(LEVELS) + 1, g.quantile(0.75).reindex(LEVELS) + 1,
                             alpha=0.15)
        plt.yscale("log")
        plt.xticks(x, [LEVEL_LABEL[l] for l in LEVELS])
        plt.ylabel("nodos de búsqueda + 1 (log)")
        plt.title("Costo del clásico y qué aporta la propagación (rango intercuartil)")
        plt.legend(fontsize=8)
        plt.grid(alpha=0.3, which="both")
        plt.tight_layout()
        plt.savefig(fig / "03_classical_nodes.png", dpi=150)
        plt.close()

    # ---------------- hybrid ablation
    abl_rows = []
    if not hy.empty:
        labels = [
            ("loop", "Híbrido completo (verificador localiza + hasta 5 rondas)"),
            ("loop_noloc", "Verificador sin localizar (re-traduce todo)"),
            ("loop_norepair", "Sin reparación clásica del teselado"),
            ("round1", "Sin ciclo de corrección (1 ronda)"),
            ("round1_nouniq", "Sin corrección ni chequeo de unicidad"),
            ("regex", "Sin LLM (parser regex) – texto conocido"),
            ("loop_unseen", "Híbrido completo – texto nuevo"),
            ("regex_unseen", "Sin LLM (parser regex) – texto nuevo"),
        ]
        for v, lab in labels:
            d = hy[hy.variant == v]
            if d.empty:
                continue
            m, lo, hi = boot_ci(d.groupby("id").correct.mean().values)
            abl_rows.append({"variant": v, "label": lab, "instances": d.id.nunique(), "runs": len(d),
                             "acc": m, "lo": lo, "hi": hi,
                             "silent_wrong": (d.failure == "silent_wrong_parse").mean()})
        abl = pd.DataFrame(abl_rows)
        abl.to_csv(res / "summary_ablation.csv", index=False)
        plt.figure(figsize=(8, 4.5))
        y = np.arange(len(abl))
        plt.barh(y, abl.acc * 100, xerr=[(abl.acc - abl.lo) * 100, (abl.hi - abl.acc) * 100],
                 color="#2f855a", alpha=0.8, capsize=4)
        plt.barh(y, abl.silent_wrong * 100, color="#c53030", alpha=0.9, label="error silencioso")
        plt.yticks(y, abl.label, fontsize=8)
        plt.gca().invert_yaxis()
        plt.xlabel("% correcto (verde, IC 95%)  |  % error silencioso (rojo)")
        plt.title("Ablación del híbrido")
        plt.legend(loc="lower right")
        plt.xlim(0, 105)
        plt.tight_layout()
        plt.savefig(fig / "04_ablation.png", dpi=150)
        plt.close()

        # fig 6: what the feedback loop does (rounds used)
        d = hy[hy.variant == "loop"]
        if not d.empty:
            ct = pd.crosstab(d.level, d.rounds.astype(int)).reindex(LEVELS).fillna(0)
            ct.index = [LEVEL_LABEL[l] for l in ct.index]
            ct.plot(kind="bar", stacked=True, figsize=(8, 4.5), colormap="Greens")
            plt.ylabel("corridas")
            plt.title("Rondas del ciclo LLM ↔ verificador que usó el híbrido")
            plt.legend(title="rondas")
            plt.xticks(rotation=0)
            plt.tight_layout()
            plt.savefig(fig / "06_hybrid_rounds.png", dpi=150)
            plt.close()

    # ---------------- failure taxonomy
    tax = []
    for k, d in arms.items():
        for _, r in d.iterrows():
            tax.append({"arm": k, "level": r.level, "class": failure_class(k, r.failure), "raw": r.failure})
    tax = pd.DataFrame(tax)
    if not tax.empty:
        t = pd.crosstab(tax.arm, tax["class"])
        t.to_csv(res / "summary_failures.csv")
        pd.crosstab([tax.arm, tax["class"]], tax.raw).to_csv(res / "summary_failures_raw.csv")
        (t.div(t.sum(axis=1), axis=0) * 100).plot(kind="barh", stacked=True, figsize=(8, 4.5),
                                                   colormap="tab10")
        plt.xlabel("% de corridas")
        plt.title("Taxonomía de fallos por brazo")
        plt.legend(fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=3)
        plt.tight_layout()
        plt.savefig(fig / "05_failures.png", dpi=150)
        plt.close()

    # ---------------- cost: tokens
    if not ll.empty or not hy.empty:
        plt.figure(figsize=(8, 4.5))
        for k in ("LLM", "Híbrido"):
            d = arms[k]
            if d.empty:
                continue
            tok = (d.tokens_in + d.tokens_out).groupby(d.level).median().reindex(LEVELS)
            plt.plot(x, tok, marker="o", color=COLORS[k], label=k)
        plt.xticks(x, [LEVEL_LABEL[l] for l in LEVELS])
        plt.ylabel("tokens por instancia (mediana, entrada + salida)")
        plt.title("Costo en tokens")
        plt.legend()
        plt.grid(alpha=0.3)
        plt.tight_layout()
        plt.savefig(fig / "07_tokens.png", dpi=150)
        plt.close()

    # ---------------- reproducibility + scorecard
    sc = []
    for k, d in arms.items():
        if d.empty:
            continue
        per = d.groupby("id").correct.mean()
        m, lo, hi = boot_ci(per.values)
        rep = distinct_answers(d) if d.seed.nunique() > 1 else pd.Series([1] * d.id.nunique())
        cost = (f"{d.nodes.median():.0f} nodos (mediana)" if k == "Clásico"
                else f"{(d.tokens_in + d.tokens_out).median():.0f} tokens (mediana)")
        fails = d[~d.correct].failure.map(lambda f: failure_class(k, f)).value_counts()
        sc.append({
            "arm": k,
            "correctness": f"{d.correct.sum()}/{len(d)} corridas; {m * 100:.1f}% [{lo * 100:.1f}, {hi * 100:.1f}]",
            "cost": cost,
            "latency": f"{d.seconds.median():.3g} s / {d.seconds.quantile(0.95):.3g} s",
            "repro": f"{rep.mean():.2f} respuestas distintas por instancia (máx {rep.max()})",
            "failure": fails.index[0] if len(fails) else "ninguno observado",
        })
    pd.DataFrame(sc).to_csv(res / "summary_scorecard.csv", index=False)
    with open(res / "scorecard.md", "w", encoding="utf-8") as f:
        f.write("| Eje | " + " | ".join(r["arm"] for r in sc) + " |\n")
        f.write("|---" * (len(sc) + 1) + "|\n")
        for key, lab in [("correctness", "Correctitud"), ("cost", "Costo"), ("latency", "Latencia (mediana / p95)"),
                         ("repro", "Reproducibilidad"), ("failure", "Modo de fallo principal")]:
            f.write(f"| {lab} | " + " | ".join(r[key] for r in sc) + " |\n")
    print(json.dumps({"figures": sorted(p.name for p in fig.glob("*.png"))}, indent=1))
    print(acc.to_string(index=False))


if __name__ == "__main__":
    sys.exit(main())
