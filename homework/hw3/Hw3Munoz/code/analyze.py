"""Tablas resumen, pruebas estadísticas y figuras a partir de los CSV crudos.

Uso (desde barrera/):  python code/analyze.py
Lee results/*.csv y escribe results/summary_*.csv, results/stats_tests.csv y fig/*.png.
Las figuras del brazo LLM solo se generan si ya existe results/llm_samples.csv.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt          # noqa: E402
import numpy as np                       # noqa: E402
import pandas as pd                      # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
try:                                  # consola de Windows: acentos y flechas
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass
RES, FIG = ROOT / "results", ROOT / "fig"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from problems import SUCCESS, TSP_SUCCESS_GAP   # noqa: E402

# paleta categórica validada (orden fijo; el color sigue a la entidad, no al rango)
COLORS = {"GA-tuned": "#6a4ce2", "GA": "#257de0", "SA": "#f47230", "PSO": "#00b894", "ACO": "#00b894",
          "ABC": "#f2a600", "RS": "#ee7fac", "HC-restarts": "#008a17", "NN+2opt": "#008a17"}
STYLES = {"GA-tuned": (0, (1, 1)), "GA": "-", "SA": "--", "PSO": "-.", "ACO": "-.", "ABC": "-",
          "RS": ":", "HC-restarts": (0, (5, 1, 1, 1)), "NN+2opt": (0, (5, 1, 1, 1))}
ORDER_C = ["GA", "SA", "PSO", "ABC", "RS", "HC-restarts"]
ORDER_T = ["GA", "SA", "ACO", "ABC", "RS", "NN+2opt"]
TXT, GRID = "#191919", "#e6e6e6"

plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#9c9c9c", "axes.labelcolor": TXT,
                     "xtick.color": "#666666", "ytick.color": "#666666",
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "legend.frameon": False, "savefig.dpi": 160})


# -----------------------------------------------------------------------------
# estadística
# -----------------------------------------------------------------------------

def rank_sum_p(a, b):
    """Mann–Whitney U bilateral, aproximación normal con corrección por empates."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    n1, n2 = len(a), len(b)
    allv = np.concatenate([a, b])
    order = allv.argsort(kind="mergesort")
    ranks = np.empty(len(allv))
    sv = allv[order]
    i = 0
    while i < len(sv):                                   # rangos promedio en empates
        j = i
        while j + 1 < len(sv) and sv[j + 1] == sv[i]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2 + 1
        i = j + 1
    U = ranks[:n1].sum() - n1 * (n1 + 1) / 2
    _, counts = np.unique(allv, return_counts=True)
    N = n1 + n2
    sigma = np.sqrt(n1 * n2 / 12 * ((N + 1) - (counts**3 - counts).sum() / (N * (N - 1))))
    if sigma == 0:
        return 1.0
    z = (U - n1 * n2 / 2) / sigma
    from math import erfc, sqrt
    return float(erfc(abs(z) / sqrt(2)))


def load_runs():
    runs = pd.read_csv(RES / "bakeoff_runs.csv")
    bks = pd.read_csv(RES / "tsp_bks.csv").set_index("n")["bks_length"]
    # el "mejor conocido" final es el mínimo entre la referencia y TODAS las corridas
    for n in bks.index:
        m = runs[(runs.kind == "tsp") & (runs["size"] == n)]["best"].min()
        bks[n] = min(bks[n], m)
    runs["gap"] = np.nan
    t = runs.kind == "tsp"
    runs.loc[t, "gap"] = runs.loc[t, "best"] / runs.loc[t, "size"].map(bks) - 1
    runs.loc[t & (runs["gap"] < 1e-6), "gap"] = 0.0          # ruido de redondeo = mismo tour
    runs["success"] = False
    for p, thr in SUCCESS.items():
        m = runs.problem == p
        runs.loc[m, "success"] = runs.loc[m, "best"] < thr
    runs.loc[t, "success"] = runs.loc[t, "gap"] <= TSP_SUCCESS_GAP
    return runs, bks


def summaries(runs):
    rows = []
    for (kind, prob, size, algo), g in runs.groupby(["kind", "problem", "size", "algo"]):
        v = g["gap"] * 100 if kind == "tsp" else g["best"]
        rows.append({"problem": prob, "size": size, "algo": algo, "seeds": len(g),
                     "budget": int(g["budget"].iloc[0]),
                     "metric": "gap_% vs mejor conocido" if kind == "tsp" else "f(x) mejor",
                     "mean": v.mean(), "std": v.std(ddof=1), "median": v.median(),
                     "q25": v.quantile(.25), "q75": v.quantile(.75), "min": v.min(),
                     "success_rate": g["success"].mean(),
                     "wall_s_median": g["wall_s"].median(), "wall_s_p95": g["wall_s"].quantile(.95)})
    s = pd.DataFrame(rows)
    s["rank"] = s.groupby(["problem", "size"])["median"].rank(method="min")
    s.to_csv(RES / "summary_bakeoff.csv", index=False, float_format="%.6g")

    tests = []
    for (prob, size), g in runs.groupby(["problem", "size"]):
        med = g.groupby("algo")["best"].median().sort_values()
        meta = [a for a in med.index if a not in ("RS", "HC-restarts", "NN+2opt")]
        base = "NN+2opt" if prob == "tsp" else "HC-restarts"
        best = meta[0]
        for other in ("RS", base):
            a = g[g.algo == best]["best"].values
            b = g[g.algo == other]["best"].values
            tests.append({"problem": prob, "size": size, "best_metaheuristic": best,
                          "vs": other, "median_best": np.median(a), "median_vs": np.median(b),
                          "best_wins": bool(np.median(a) < np.median(b)),
                          "p_mann_whitney": rank_sum_p(a, b)})
        # ¿cuántas metaheurísticas pierden contra random search?
        rs = g[g.algo == "RS"]["best"].values
        for m in meta:
            a = g[g.algo == m]["best"].values
            if np.median(a) >= np.median(rs):
                tests.append({"problem": prob, "size": size, "best_metaheuristic": m,
                              "vs": "RS (pierde o empata)", "median_best": np.median(a),
                              "median_vs": np.median(rs), "best_wins": False,
                              "p_mann_whitney": rank_sum_p(a, rs)})
    pd.DataFrame(tests).to_csv(RES / "stats_tests.csv", index=False, float_format="%.6g")
    return s


# -----------------------------------------------------------------------------
# figuras
# -----------------------------------------------------------------------------

def _band(ax, df, algo, transform=lambda v: v):
    piv = df[df.algo == algo].pivot_table(index="evals", columns="seed", values="best_so_far")
    piv = transform(piv)
    q = piv.quantile([.25, .5, .75], axis=1).T
    ax.fill_between(q.index, q[.25], q[.75], color=COLORS[algo], alpha=0.18, lw=0)
    ax.plot(q.index, q[.5], color=COLORS[algo], ls=STYLES[algo], lw=1.6, label=algo)


def fig_convergence_continuous(conv, tuned=None):
    fig, axes = plt.subplots(2, 3, figsize=(11, 6.2), constrained_layout=True)
    for r, prob in enumerate(["rastrigin", "rosenbrock"]):
        for c, d in enumerate([2, 10, 30]):
            ax = axes[r, c]
            df = conv[(conv.problem == prob) & (conv["size"] == d)]
            for algo in ORDER_C:
                _band(ax, df, algo, transform=lambda v: v + 1e-8)
            if tuned is not None:                 # GA ajustado: solo la mediana, sin banda
                dt = tuned[(tuned.problem == prob) & (tuned["size"] == d)]
                med = dt.pivot_table(index="evals", columns="seed",
                                     values="best_so_far").median(axis=1) + 1e-8
                ax.plot(med.index, med.values, color=COLORS["GA-tuned"],
                        ls=STYLES["GA-tuned"], lw=1.4, label="GA-tuned (aparte)")
            ax.set_xscale("log"); ax.set_yscale("log")
            ax.set_title(f"{prob.capitalize()} · d = {d}", color=TXT, loc="left")
            ax.set_xlabel("evaluaciones de la función objetivo")
            if c == 0:
                ax.set_ylabel("mejor f(x) hasta ahora (+1e-8)")
    axes[0, 0].legend(ncol=2, fontsize=8)
    fig.suptitle("Convergencia continua — mediana y banda IQR sobre 20 semillas "
                 "(presupuesto 5 000·d evaluaciones)", color=TXT, x=0.01, ha="left")
    fig.savefig(FIG / "fig1_convergence_continuous.png")
    plt.close(fig)


def fig_convergence_tsp(conv, bks):
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.6), constrained_layout=True)
    for c, n in enumerate([20, 30, 50]):
        ax = axes[c]
        df = conv[(conv.problem == "tsp") & (conv["size"] == n)]
        for algo in ORDER_T:
            _band(ax, df, algo, transform=lambda v, n=n: 100 * (v / bks[n] - 1) + 0.01)
        ax.set_xscale("log"); ax.set_yscale("log")
        ax.set_title(f"TSP · n = {n}", color=TXT, loc="left")
        ax.set_xlabel("evaluaciones (tours completos puntuados)")
        if c == 0:
            ax.set_ylabel("brecha vs mejor conocido (%, +0,01)")
    axes[0].legend(ncol=2, fontsize=8)
    fig.suptitle("Convergencia TSP — mediana y banda IQR sobre 20 semillas "
                 "(presupuesto 1 000·n evaluaciones)", color=TXT, x=0.01, ha="left")
    fig.savefig(FIG / "fig2_convergence_tsp.png")
    plt.close(fig)


def fig_final_distributions(runs):
    """Escalamiento: distribución final por tamaño (cada punto = una semilla)."""
    panels = [("rastrigin", ORDER_C, "best"), ("rosenbrock", ORDER_C, "best"),
              ("tsp", ORDER_T, "gap")]
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.8), constrained_layout=True)
    rng = np.random.default_rng(0)
    for ax, (prob, order, col) in zip(axes, panels):
        sizes = sorted(runs[runs.problem == prob]["size"].unique())
        width = 0.8 / len(order)
        for k, algo in enumerate(order):
            for si, s in enumerate(sizes):
                v = runs[(runs.problem == prob) & (runs["size"] == s) & (runs.algo == algo)][col]
                v = (v * 100 if col == "gap" else v) + (0.01 if col == "gap" else 1e-8)
                x = si + (k - (len(order) - 1) / 2) * width
                ax.scatter(x + rng.uniform(-width / 4, width / 4, len(v)), v, s=8,
                           color=COLORS[algo], alpha=0.55, lw=0,
                           label=algo if si == 0 else None)
                ax.plot([x - width / 2.5, x + width / 2.5], [np.median(v)] * 2,
                        color=TXT, lw=1.2)
        ax.set_yscale("log")
        ax.set_xticks(range(len(sizes)))
        ax.set_xticklabels([f"{'n' if prob == 'tsp' else 'd'} = {s}" for s in sizes])
        ax.set_title(prob.capitalize() if prob != "tsp" else "TSP", color=TXT, loc="left")
        ax.set_ylabel("brecha final (%)" if col == "gap" else "f(x) final")
        ax.legend(fontsize=7, ncol=2, markerscale=1.5)
    fig.suptitle("Resultado final por tamaño — cada punto es una semilla; la raya negra es la mediana",
                 color=TXT, x=0.01, ha="left")
    fig.savefig(FIG / "fig3_scaling_final.png")
    plt.close(fig)


def fig_hyper():
    h = pd.read_csv(RES / "hyper_ga_runs.csv")
    agg = h.groupby(["problem", "pop_size", "sigma"])["best"].agg(["mean", "std", "median"]).reset_index()
    agg.to_csv(RES / "summary_hyper_ga.csv", index=False, float_format="%.6g")
    # ¿qué parámetro importa? descomposición de varianza (ANOVA de dos vías, balanceada)
    imp = []
    for prob, g in h.groupby("problem"):
        y = np.log10(g["best"] + 1e-8)
        gm = y.mean()
        ss_tot = ((y - gm) ** 2).sum()
        ss_pop = sum(len(v) * (v.mean() - gm) ** 2 for _, v in y.groupby(g["pop_size"]))
        ss_sig = sum(len(v) * (v.mean() - gm) ** 2 for _, v in y.groupby(g["sigma"]))
        ss_cell = sum(len(v) * (v.mean() - gm) ** 2 for _, v in y.groupby([g["pop_size"], g["sigma"]]))
        imp.append({"problem": prob, "share_pop_size": ss_pop / ss_tot,
                    "share_sigma": ss_sig / ss_tot,
                    "share_interaction": (ss_cell - ss_pop - ss_sig) / ss_tot,
                    "share_seed_noise": 1 - ss_cell / ss_tot})
    pd.DataFrame(imp).to_csv(RES / "hyper_importance.csv", index=False, float_format="%.4f")
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), constrained_layout=True)
    for ax, prob in zip(axes, ["rastrigin", "rosenbrock"]):
        piv = agg[agg.problem == prob].pivot(index="pop_size", columns="sigma", values="median")
        data = np.log10(piv.values + 1e-8)
        im = ax.imshow(data, cmap="Blues_r", aspect="auto", origin="lower")
        ax.set_xticks(range(piv.shape[1])); ax.set_xticklabels(piv.columns)
        ax.set_yticks(range(piv.shape[0])); ax.set_yticklabels(piv.index)
        ax.set_xlabel("σ de mutación (fracción del rango)")
        ax.set_ylabel("tamaño de población")
        ax.grid(False)
        for i in range(piv.shape[0]):
            for j in range(piv.shape[1]):
                v = piv.values[i, j]
                dark = im.norm(data[i, j]) < 0.45          # Blues_r: valor bajo = celda oscura
                ax.text(j, i, f"{v:.3g}", ha="center", va="center", fontsize=8,
                        color="white" if dark else TXT)
        ax.set_title(f"GA · {prob.capitalize()} d = 10 — mediana de f(x), 5 semillas",
                     color=TXT, loc="left", fontsize=9)
        fig.colorbar(im, ax=ax, label="log10 f(x) (más oscuro = mejor)", shrink=0.85)
    fig.savefig(FIG / "fig4_hyper_ga_heatmap.png")
    plt.close(fig)
    return agg


def fig_ablation(runs):
    """Rastrigin original vs desplazado vs desplazado+rotado (mismo protocolo)."""
    path = RES / "ablation_structure_runs.csv"
    if not path.exists():
        return None
    a = pd.read_csv(path)
    base = runs[(runs.problem == "rastrigin") & runs["size"].isin([10, 30])][a.columns.intersection(runs.columns)]
    a = pd.concat([base, a], ignore_index=True)
    a["success"] = a["best"] < SUCCESS["rastrigin"]
    g = a.groupby(["problem", "size", "algo"])
    out = pd.DataFrame({"median": g["best"].median(), "q25": g["best"].quantile(.25),
                        "q75": g["best"].quantile(.75), "mean": g["best"].mean(),
                        "std": g["best"].std(), "success_rate": g["success"].mean()}).reset_index()
    out.to_csv(RES / "summary_ablation.csv", index=False, float_format="%.6g")
    variants = ["rastrigin", "rastrigin+shift", "rastrigin+shift+rot"]
    labels = ["original\n(óptimo en el centro)", "desplazado", "desplazado\n+ rotado"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8), constrained_layout=True)
    for ax, d in zip(axes, [10, 30]):
        for k, algo in enumerate(ORDER_C):
            med = [out[(out.problem == v) & (out["size"] == d) & (out.algo == algo)]["median"].iloc[0]
                   for v in variants]
            ax.plot(range(3), np.array(med) + 1e-8, color=COLORS[algo], ls=STYLES[algo],
                    marker="o", ms=5, lw=1.5, label=algo)
        ax.set_yscale("log")
        ax.set_xticks(range(3)); ax.set_xticklabels(labels)
        ax.set_ylabel("mediana de f(x) final (+1e-8)")
        ax.set_title(f"Rastrigin d = {d} · 20 semillas · 5 000·d evaluaciones", color=TXT, loc="left")
    axes[0].legend(ncol=2, fontsize=8)
    fig.suptitle("Control de estructura: ¿qué queda de la ventaja del ABC sin separabilidad ni óptimo centrado?",
                 color=TXT, x=0.01, ha="left")
    fig.savefig(FIG / "fig5_ablation_structure.png")
    plt.close(fig)
    return out


def fig_llm():
    path = RES / "llm_samples.csv"
    if not path.exists():
        print("  (sin results/llm_samples.csv: se omiten las figuras del brazo LLM)")
        return None
    s = pd.read_csv(path)
    ga = pd.read_csv(RES / "llm_ga_params_history.csv")
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.9), constrained_layout=True,
                             gridspec_kw={"width_ratios": [1.5, 1]})
    ax = axes[0]
    g50 = ga[ga.budget == 50].pivot_table(index="eval", columns="seed", values="best_so_far")
    q = g50.quantile([.25, .5, .75], axis=1).T
    ax.fill_between(q.index, q[.25], q[.75], color="#257de0", alpha=0.18, lw=0)
    ax.plot(q.index, q[.5], color="#257de0", lw=1.8, label="GA-params (mediana, 10 semillas)")
    s["eval"] = s["sample"] + 1
    for k, (run, g) in enumerate(s.groupby("run")):
        ax.plot(g["eval"], g["best_so_far"], color="#f47230", lw=1.1, alpha=0.8,
                ls="-" if k == 0 else "--", label="FunSearch (cada corrida)" if k == 0 else None)
    ax.axhline(1.0, color="#9c9c9c", lw=0.8)
    ax.text(1, 1.002, "vecino más cercano", color="#666666", fontsize=7, va="bottom")
    ax.set_xlabel("llamadas al evaluador (= unidades de presupuesto)")
    ax.set_ylabel("mejor puntaje en entrenamiento (largo / NN)")
    ax.set_title("Presupuesto igual: 50 llamadas al evaluador por corrida", color=TXT, loc="left")
    ax.legend(fontsize=8)

    ax = axes[1]
    st = s[s.status != "seed"]["status"].value_counts()
    order = [c for c in ["ok", "no_code", "syntax_error", "rejected", "runtime_error",
                         "invalid_output", "timeout", "llm_timeout", "llm_error"] if c in st.index]
    vals = [st[c] for c in order]
    ax.barh(range(len(order)), vals, color=["#00b894" if c == "ok" else "#9c9c9c" for c in order],
            height=0.6)
    ax.set_yticks(range(len(order))); ax.set_yticklabels(order)
    ax.invert_yaxis()
    tot = sum(vals)
    for i, v in enumerate(vals):
        ax.text(v, i, f" {v} ({100 * v / tot:.0f} %)", va="center", fontsize=8, color=TXT)
    ax.set_xlabel("muestras del LLM")
    ax.set_title(f"Destino de las {tot} muestras del LLM", color=TXT, loc="left")
    ax.grid(axis="y", visible=False)
    fig.savefig(FIG / "fig6_llm_vs_ga_params.png")
    plt.close(fig)

    t = pd.read_csv(RES / "llm_test.csv")
    t = t[t.status == "ok"]
    arms = ["NN", "GA-params B=50", "GA-params B=500", "FunSearch", "NN+2opt (ref.)"]
    arms = [a for a in arms if a in set(t.arm)]
    fig, ax = plt.subplots(figsize=(8, 3.6), constrained_layout=True)
    cols = {"NN": "#9c9c9c", "GA-params B=50": "#257de0", "GA-params B=500": "#6a4ce2",
            "FunSearch": "#f47230", "NN+2opt (ref.)": "#008a17"}
    rng = np.random.default_rng(1)
    for si, n in enumerate([20, 30, 50]):
        for k, a in enumerate(arms):
            v = t[(t.arm == a) & (t.n == n)].groupby("id")["ratio_vs_nn"].mean()
            x = si + (k - (len(arms) - 1) / 2) * 0.16
            ax.scatter(x + rng.uniform(-.03, .03, len(v)), v, s=14, color=cols[a], lw=0,
                       alpha=0.8, label=a if si == 0 else None)
            ax.plot([x - .06, x + .06], [v.median()] * 2, color=TXT, lw=1.2)
    ax.axhline(1.0, color="#9c9c9c", lw=0.8)
    ax.set_xticks(range(3)); ax.set_xticklabels(["n = 20", "n = 30", "n = 50"])
    ax.set_ylabel("largo / NN (prueba, menor es mejor)")
    ax.set_title("Generalización a 30 instancias nuevas — cada punto es una corrida/semilla",
                 color=TXT, loc="left")
    ax.legend(fontsize=7, ncol=3)
    fig.savefig(FIG / "fig7_llm_test_generalization.png")
    plt.close(fig)
    return s


if __name__ == "__main__":
    FIG.mkdir(exist_ok=True)
    runs, bks = load_runs()
    summ = summaries(runs)
    conv = pd.read_csv(RES / "convergence.csv")
    tuned = None
    if (RES / "bakeoff_ga_tuned_runs.csv").exists():
        tr = pd.read_csv(RES / "bakeoff_ga_tuned_runs.csv")
        tr["success"] = [b < SUCCESS[p] for p, b in zip(tr.problem, tr["best"])]
        g = tr.groupby(["problem", "size"])
        out = pd.DataFrame({"mean": g["best"].mean(), "std": g["best"].std(),
                            "median": g["best"].median(), "q25": g["best"].quantile(.25),
                            "q75": g["best"].quantile(.75),
                            "success_rate": g["success"].mean()}).reset_index()
        def _rank(r):
            m = summ[(summ.problem == r.problem) & (summ["size"] == r["size"])]["median"]
            return int((m < r["median"]).sum()) + 1
        out["rank_if_added"] = out.apply(_rank, axis=1)
        out.to_csv(RES / "summary_ga_tuned.csv", index=False, float_format="%.6g")
        tuned = pd.read_csv(RES / "convergence_ga_tuned.csv")
    fig_convergence_continuous(conv, tuned)
    fig_convergence_tsp(conv, bks)
    fig_final_distributions(runs)
    if (RES / "hyper_ga_runs.csv").exists():
        fig_hyper()
    fig_ablation(runs)
    fig_llm()
    print("figuras en fig/, resúmenes en results/summary_*.csv")
