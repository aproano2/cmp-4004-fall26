"""Figuras del brazo LLM: convergencia por candidato y estados de los programas.

Lee results/llm_curvas.csv y results/llm_candidatos.csv y escribe
fig/llm_convergencia.png y fig/llm_estados.png. (El costo por ronda lo dibuja figuras.py.)
"""
import csv
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
RES, FIG = RAIZ / "results", RAIZ / "fig"
COLORES = {"funsearch_llm": "#56B4E9", "ga_parametrico": "#0072B2",
           "aleatoria_parametrica": "#777777"}


def leer(n):
    with open(RES / n, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    curvas = defaultdict(dict)
    for r in leer("llm_curvas.csv"):
        curvas[r["brazo"]].setdefault(int(r["semilla"]), []).append(
            (int(r["candidato"]), float(r["mejor_hasta_ahora"])))
    nn = float([r for r in leer("llm_comparacion.csv") if r["brazo"] == "vecino_cercano"][0]["entrenamiento"])
    fig, ax = plt.subplots(figsize=(9, 5))
    for brazo, por_semilla in curvas.items():
        m = np.array([[v for _, v in sorted(c)] for c in por_semilla.values()])
        x = np.arange(1, m.shape[1] + 1)
        q1, med, q3 = np.quantile(m, [.25, .5, .75], axis=0)
        ax.step(x, med, where="post", color=COLORES[brazo], label=f"{brazo} ({len(m)} semillas)",
                linestyle=":" if brazo == "aleatoria_parametrica" else "-",
                lw=3 if brazo == "funsearch_llm" else 1.6, zorder=3 if brazo == "funsearch_llm" else 2)
        ax.fill_between(x, q1, q3, step="post", color=COLORES[brazo], alpha=.18)
    ax.axhline(nn, color="#882255", linestyle="--", lw=1, label="vecino más cercano (sin búsqueda)", zorder=4)
    ax.set(xlabel="Heurísticas candidatas evaluadas (presupuesto)",
           ylabel="Mejor largo medio en entrenamiento",
           title="Brazo LLM vs GA paramétrico · mediana e IQR\n"
                 "(el LLM queda en el vecino más cercano en 9 de 10 semillas)")
    ax.grid(alpha=.2)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / "llm_convergencia.png", dpi=170)
    plt.close(fig)

    cand = [r for r in leer("llm_candidatos.csv") if r["llamada"] != "0"]
    c = Counter(r["estado"] for r in cand)
    estados = [e for e, _ in c.most_common()]
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(estados, [100 * c[e] / len(cand) for e in estados],
           color=["#009E73" if e == "ok" else "#D55E00" for e in estados])
    for i, e in enumerate(estados):
        ax.text(i, 100 * c[e] / len(cand) + 1, str(c[e]), ha="center", fontsize=9)
    ax.set(ylabel="% de programas generados", title=f"Estados de los {len(cand)} programas del LLM")
    ax.tick_params(axis="x", labelrotation=20)
    fig.tight_layout()
    fig.savefig(FIG / "llm_estados.png", dpi=170)
    plt.close(fig)
    print("listo: fig/llm_convergencia.png, fig/llm_estados.png")


if __name__ == "__main__":
    main()
