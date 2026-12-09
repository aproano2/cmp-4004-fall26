"""results/*.csv -> results/summary.md + fig/*.png. Uso: python analyze.py"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from ladder import ROOT

ARMS = ["classical", "llm", "hybrid", "ablation_random", "ablation_hamming"]
NAMES = {"classical": "Clásico (BFS)", "llm": "LLM solo", "hybrid": "Híbrido",
         "ablation_random": "Sin LLM: azar", "ablation_hamming": "Sin LLM: Hamming"}


def ci(values, n=5000):
    """Media e IC 95 % por bootstrap sobre instancias (las semillas ya vienen promediadas)."""
    v = np.asarray(values, float)
    means = np.random.default_rng(0).choice(v, (n, len(v))).mean(axis=1)
    return v.mean(), np.percentile(means, 2.5), np.percentile(means, 97.5)


def fmt(values, scale=100, unit=" %"):
    m, lo, hi = (x * scale for x in ci(values))
    return f"{m:.1f}{unit} [{lo:.1f}, {hi:.1f}]"


def md(header, rows):
    return "\n".join(["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
                     + ["| " + " | ".join(map(str, r)) + " |" for r in rows])


def by_level(per, metric, title, ylabel, name, scale=100):
    plt.figure(figsize=(7, 4.5))
    levels = sorted(per.distance.unique())
    for k, arm in enumerate(ARMS):
        stats = [ci(per[(per.arm == arm) & (per.distance == d)][metric]) for d in levels]
        m, lo, hi = (np.array(x) * scale for x in zip(*stats))
        plt.errorbar(np.array(levels) + (k - 2) * 0.05, m, [m - lo, hi - m], marker="o", capsize=3, label=NAMES[arm])
    plt.title(title)
    plt.xlabel("Distancia óptima (pasos)")
    plt.ylabel(ylabel)
    plt.xticks(levels)
    plt.legend(fontsize=8)
    save(name)


def save(name):
    plt.tight_layout()
    plt.savefig(ROOT / "fig" / f"{name}.png", dpi=150)
    plt.close()


def main():
    (ROOT / "fig").mkdir(exist_ok=True)
    runs = pd.read_csv(ROOT / "results" / "runs.csv")
    runs["total_tokens"] = runs.tokens_in + runs.tokens_out
    per = runs.groupby(["arm", "distance", "id"], as_index=False)[
        ["success", "optimal", "seconds", "total_tokens", "calls"]].mean()
    out = ["# Resumen generado por code/analyze.py", "",
           f"Instancias: {runs.id.nunique()}. Corridas: {len(runs)}. Intervalos: bootstrap 95 % sobre instancias.", ""]

    rows = []
    for arm in ARMS:
        p, r = per[per.arm == arm], runs[runs.arm == arm]
        rows.append([NAMES[arm], fmt(p.success), fmt(p.optimal),
                     f"{r.seconds.median():.4g} / {r.seconds.quantile(.95):.4g}",
                     fmt(p.total_tokens, 1, ""), f"{p.calls.mean():.1f}",
                     f"{r.groupby('id').path.nunique(dropna=False).mean():.2f}"])
    out += ["## Global", md(["Brazo", "Éxito", "Óptimo", "Latencia s (mediana / p95)", "Tokens por instancia",
                              "Llamadas", "Respuestas distintas entre semillas"], rows), ""]

    for metric, title in (("success", "Éxito"), ("optimal", "Camino óptimo")):
        levels = sorted(per.distance.unique())
        out += [f"## {title} por nivel", md(["Brazo"] + [f"d={d}" for d in levels], [
            [NAMES[a]] + [fmt(per[(per.arm == a) & (per.distance == d)][metric]) for d in levels] for a in ARMS]), ""]

    wide = per.pivot(index="id", columns="arm", values="success")
    out += ["## Ablación (diferencia pareada de éxito, puntos porcentuales)", md(["Comparación", "Diferencia"], [
        [f"Híbrido vs. {NAMES[a]}", fmt(wide.hybrid - wide[a], 100, " pp")]
        for a in ("ablation_random", "ablation_hamming", "llm")]), ""]

    fails = pd.crosstab(runs.arm, runs.status).reindex(ARMS).fillna(0).astype(int)
    out += ["## Taxonomía de fallos (número de corridas)",
            md(["Brazo"] + list(fails.columns), [[NAMES[a]] + list(fails.loc[a]) for a in ARMS]), ""]
    if "rejected" in runs:
        h = runs[runs.arm == "hybrid"]
        out += [f"Híbrido: elecciones fuera de la lista rechazadas = {int(h.rejected.sum())} de {int(h.calls.sum())} llamadas.", ""]
    out += ["## Ejemplos de fallos"]
    for (arm, status), g in runs[(runs.success == 0)].groupby(["arm", "status"]):
        e = g.iloc[0]
        out.append(f"- {NAMES[arm]} · `{status}` · {e.id} (semilla {e.seed}): `{e.path}`")

    repro = ROOT / "results" / "repro.csv"
    if repro.exists():
        r = pd.read_csv(repro)
        n = r.groupby("id").path.nunique(dropna=False)
        out += ["", "## Reproducibilidad", f"LLM, misma semilla, 5 repeticiones sin caché, {len(n)} instancias: "
                f"{n.mean():.2f} respuestas distintas de media (máximo {n.max()})."]
    (ROOT / "results" / "summary.md").write_text("\n".join(out) + "\n", encoding="utf-8")

    by_level(per, "success", "Éxito según dificultad", "% de éxito", "1_exito")
    by_level(per, "optimal", "Caminos óptimos según dificultad", "% óptimo", "2_optimo")
    by_level(per, "seconds", "Latencia media por instancia", "segundos", "3_latencia", scale=1)

    fails.drop(columns="ok", errors="ignore").rename(index=NAMES).plot.barh(stacked=True, figsize=(8, 4.5))
    plt.title("Taxonomía de fallos")
    plt.xlabel("corridas fallidas")
    plt.ylabel("")
    plt.legend(fontsize=8)
    save("4_fallos")

    stats = [ci(per[per.arm == a].success) for a in ("hybrid", "ablation_random", "ablation_hamming")]
    m, lo, hi = (np.array(x) * 100 for x in zip(*stats))
    plt.figure(figsize=(6, 4))
    plt.bar(["Híbrido (LLM)", "Sin LLM: azar", "Sin LLM: Hamming"], m, yerr=[m - lo, hi - m], capsize=5)
    plt.title("Ablación: ¿cuánto aporta el LLM?")
    plt.ylabel("% de éxito")
    save("5_ablacion")

    plt.figure(figsize=(7, 4.5))
    plt.boxplot([runs[runs.arm == a].seconds.clip(lower=1e-5) for a in ARMS],
                tick_labels=["BFS", "LLM", "Híbrido", "Azar", "Hamming"])
    plt.yscale("log")
    plt.title("Latencia por corrida (escala log)")
    plt.ylabel("segundos")
    save("6_latencia_cajas")
    print("\n".join(out))


if __name__ == "__main__":
    main()
