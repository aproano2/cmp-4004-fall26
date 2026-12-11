"""Parte 3: tabla resumen y gráficas a partir de results/cafeteria_runs.csv."""
import csv
from collections import Counter
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

H3 = Path(__file__).resolve().parent.parent
RESULTS = H3 / "results"
FIG = H3 / "fig"
NIVELES = ["pequeño", "mediano", "grande"]


def wilson(k, n, z=1.96):
    """Intervalo de Wilson al 95% para una proporción."""
    if n == 0:
        return 0.0, 0.0
    p = k / n
    centro = (p + z * z / (2 * n)) / (1 + z * z / n)
    margen = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centro - margen), min(1.0, centro + margen)


def cargar(sufijo=""):
    with (RESULTS / f"cafeteria_runs{sufijo}.csv").open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def q(vals):
    a, b, c = np.percentile(np.array(vals, dtype=float), [25, 50, 75])
    return f"{b:.0f} [{a:.0f}, {c:.0f}]"


def resumen(filas):
    print("| Nivel | Productos | LLM válido | LLM óptimo | Puntaje LLM / óptimo (válidos) | "
          "Nodos clásico | Nodos clásico por puntaje | Nodos híbrido | Híbrido < clásico |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for nivel in NIVELES + ["total"]:
        g = [r for r in filas if nivel == "total" or r["nivel"] == nivel]
        n = len(g)
        val = sum(int(r["llm_valido"]) for r in g)
        opt = sum(int(r["llm_optimo"]) for r in g)
        lo_v, hi_v = wilson(val, n)
        lo_o, hi_o = wilson(opt, n)
        ratio = [int(r["llm_puntaje"]) / int(r["optimo"]) for r in g if r["llm_valido"] == "1"]
        ratio_txt = f"{np.mean(ratio):.2f}" if ratio else "—"
        menos = sum(int(r["nodos_hibrido"]) < int(r["nodos_clasico"]) for r in g)
        prod = g[0]["productos"] if nivel != "total" else "—"
        print(f"| {nivel} | {prod} | {val}/{n} [{lo_v:.2f}, {hi_v:.2f}] | {opt}/{n} [{lo_o:.2f}, {hi_o:.2f}] | "
              f"{ratio_txt} | {q([r['nodos_clasico'] for r in g])} | {q([r['nodos_clasico_puntaje'] for r in g])} | "
              f"{q([r['nodos_hibrido'] for r in g])} | {menos}/{n} |")

    errores = Counter(e for r in filas for e in r["llm_errores"].split(";") if e)
    print("\nErrores del LLM (un combo puede romper varias reglas):", dict(errores))
    print("Lectura de respuestas:", dict(Counter(r["llm_lectura"] for r in filas)))
    seg = [float(r["llm_seg"]) for r in filas if r["llm_seg"]]
    if seg:
        print(f"Segundos de inferencia por pedido: mediana {np.median(seg):.1f}, total {sum(seg):.0f}")
    for nivel in NIVELES:
        g = [r for r in filas if r["nivel"] == nivel]
        s = [float(r["llm_seg"]) for r in g if r["llm_seg"]]
        t = [int(r["llm_tokens_entrada"]) for r in g if r["llm_tokens_entrada"]]
        c = [float(r["seg_clasico"]) * 1000 for r in g]
        h = [float(r["seg_hibrido"]) * 1000 for r in g]
        print(f"  {nivel}: LLM mediana {np.median(s) if s else 0:.1f} s, tokens entrada mediana "
              f"{np.median(t) if t else 0:.0f}; clásico mediana {np.median(c):.2f} ms; híbrido {np.median(h):.2f} ms")
    # cuando el LLM fue válido, ¿la cota ayudó?
    for etiqueta, sub in (("LLM válido", [r for r in filas if r["llm_valido"] == "1"]),
                          ("LLM inválido", [r for r in filas if r["llm_valido"] == "0"])):
        if sub:
            dif = [int(r["nodos_hibrido"]) / int(r["nodos_clasico"]) for r in sub]
            sin = [int(r["nodos_hibrido_sin_cota"]) / int(r["nodos_clasico"]) for r in sub]
            print(f"{etiqueta} (n={len(sub)}): nodos híbrido / clásico mediana {np.median(dif):.2f} "
                  f"[{np.percentile(dif, 25):.2f}, {np.percentile(dif, 75):.2f}]; "
                  f"sin cota {np.median(sin):.2f}")


def graficas(filas):
    FIG.mkdir(exist_ok=True)
    brazos = [("nodos_clasico", "clásico (orden del catálogo)"),
              ("nodos_clasico_puntaje", "clásico (mayor puntaje primero)"),
              ("nodos_hibrido", "híbrido (sugerencia del LLM primero)")]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))

    ax = axes[0]
    x = np.arange(len(NIVELES))
    ancho = 0.26
    for k, (col, nombre) in enumerate(brazos):
        med, lo, hi = [], [], []
        for nivel in NIVELES:
            v = np.array([int(r[col]) for r in filas if r["nivel"] == nivel])
            a, b, c = np.percentile(v, [25, 50, 75])
            med.append(b); lo.append(b - a); hi.append(c - b)
        ax.bar(x + (k - 1) * ancho, med, ancho, yerr=[lo, hi], capsize=3, label=nombre)
    ax.set_yscale("log")
    ax.set_xticks(x, [f"{n}\n({filas_n(filas, n)} productos)" for n in NIVELES])
    ax.set_ylabel("Nodos explorados (mediana, barras = P25–P75)")
    ax.set_title("Esfuerzo de búsqueda hasta probar el óptimo")
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.25)

    ax = axes[1]
    condiciones = [("v1", filas)]
    if (RESULTS / "cafeteria_runs_v2.csv").exists():
        condiciones.append(("v2", cargar("_v2")))
    series = [(f"{v}: {etq}", col, f) for v, f in condiciones
              for col, etq in (("llm_valido", "válido"), ("llm_optimo", "óptimo"))]
    w = 0.8 / len(series)
    for k, (nombre, col, f) in enumerate(series):
        p, err = [], [[], []]
        for nivel in NIVELES:
            g = [int(r[col]) for r in f if r["nivel"] == nivel]
            kk, n = sum(g), len(g)
            lo, hi = wilson(kk, n)
            p.append(kk / n); err[0].append(kk / n - lo); err[1].append(hi - kk / n)
        ax.bar(x + (k - (len(series) - 1) / 2) * w, p, w, yerr=err, capsize=2, label=f"prompt {nombre}")
    ax.axhline(1.0, color="gray", lw=0.8, ls="--")
    ax.text(-0.4, 1.01, "clásico e híbrido: 100% óptimo", ha="left", va="bottom", fontsize=8, color="gray")
    ax.set_ylim(0, 1.15)
    ax.set_xticks(x, NIVELES)
    ax.set_ylabel("Proporción de pedidos (IC Wilson 95%)")
    ax.set_title("LLM solo (qwen2.5:3b)")
    ax.legend(fontsize=8, loc="upper right", bbox_to_anchor=(1.0, 0.95))
    ax.grid(axis="y", alpha=0.25)

    plt.tight_layout()
    fig.savefig(FIG / "cafeteria_resultados.png", dpi=180)
    plt.close(fig)


def filas_n(filas, nivel):
    return next(r["productos"] for r in filas if r["nivel"] == nivel)


if __name__ == "__main__":
    filas = cargar()
    print("## Prompt v1")
    resumen(filas)
    if (RESULTS / "cafeteria_runs_v2.csv").exists():
        print("\n## Prompt v2")
        resumen(cargar("_v2"))
    graficas(filas)
