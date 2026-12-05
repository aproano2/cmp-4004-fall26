"""Curva de escalado del Scorecard: brecha en TSP contra el número de ciudades.

Lee results/escalado.csv (4 tamaños × 10 instancias) y escribe fig/escalado_tsp.png:
mediana y banda IQR de la brecha (%) contra el mejor tour visto en cada instancia.
"""
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
ESTILO = {  # mismos colores que figuras.py; construcciones sin búsqueda en línea discontinua
    "nn_2opt": ("#882255", "-", "NN + 2-opt"),
    "aco": ("#D55E00", "-", "ACO"),
    "sa": ("#E69F00", "-", "SA"),
    "ga": ("#0072B2", "-", "GA"),
    "aleatoria": ("#777777", ":", "búsqueda aleatoria"),
    "vecino_cercano": ("#882255", "--", "vecino más cercano (sin búsqueda)"),
    "funsearch_llm_mejor": ("#56B4E9", "--", "mejor heurística del LLM (sin búsqueda)"),
    "ga_parametrico_mejor": ("#0072B2", "--", "mejores pesos del GA paramétrico (sin búsqueda)"),
}


def main():
    filas = list(csv.DictReader(open(RAIZ / "results" / "escalado.csv", encoding="utf-8")))
    mejor = defaultdict(lambda: float("inf"))
    for r in filas:
        k = int(r["n"]), int(r["instancia"])
        mejor[k] = min(mejor[k], float(r["largo"]))
    g = defaultdict(list)
    for r in filas:
        k = int(r["n"]), int(r["instancia"])
        g[r["metodo"], k[0]].append(100 * (float(r["largo"]) / mejor[k] - 1))
    tam = sorted({n for _, n in g})
    fig, ax = plt.subplots(figsize=(9, 6.2))
    for m, (color, ls, etiqueta) in ESTILO.items():
        if (m, tam[0]) not in g:
            continue
        q1, med, q3 = np.array([np.percentile(g[m, n], [25, 50, 75]) for n in tam]).T
        ax.plot(tam, med, ls, color=color, marker="o", lw=2, label=etiqueta)
        ax.fill_between(tam, q1, q3, color=color, alpha=.15)
    ax.set_yscale("symlog", linthresh=1)
    ax.set_xticks(tam)
    ax.set(xlabel="Número de ciudades (10 instancias por tamaño, presupuesto 1 000 × n)",
           ylabel="Brecha contra el mejor tour visto (%)",
           title="Escalado en TSP · mediana e IQR sobre 10 instancias")
    ax.grid(alpha=.2)
    ax.legend(fontsize=8, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.13), frameon=False)
    fig.tight_layout()
    fig.savefig(RAIZ / "fig" / "escalado_tsp.png", dpi=170)
    print("listo: fig/escalado_tsp.png")


if __name__ == "__main__":
    main()
