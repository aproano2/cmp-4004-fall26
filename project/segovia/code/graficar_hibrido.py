"""Parte 3: figuras del híbrido y Duel Scorecard de los tres métodos.

Ejecutar desde la raíz (después de hibrido.py):
    python code/graficar_hibrido.py

Genera:
  fig/tiempo_total_por_tamano.png   tiempo total por mapa (incluye la consulta al LLM)
  fig/nodos_con_sin_cota.png        nodos expandidos con y sin la cota del LLM
  results/scorecard.md              Duel Scorecard (tabla markdown)
"""
import csv
import json
import sys
from collections import Counter
from math import sqrt
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from astar import astar
from hibrido import hibrido

RAIZ = Path(__file__).resolve().parents[1]
RESULTS = RAIZ / "results"
FIG = RAIZ / "fig"
TAMANOS = (5, 7, 9, 11)


def leer(nombre):
    with open(nombre, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def si(valor):
    return str(valor).strip().lower() in ("true", "1")


def wilson(k, n, z=1.96):
    if n == 0:
        return 0.0, 0.0
    p = k / n
    centro = (p + z * z / (2 * n)) / (1 + z * z / n)
    margen = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centro - margen), min(1.0, centro + margen)


def cuartiles(valores):
    a, b, c = np.percentile(np.array(valores, dtype=float), [25, 50, 75])
    return a, b, c


def por_tamano(filas, columna):
    return {t: [float(f[columna]) for f in filas if int(f["size"]) == t] for t in TAMANOS}


def barras(ax, series, titulo, ylabel):
    x = np.arange(len(TAMANOS))
    ancho = 0.8 / len(series)
    for k, (nombre, datos, estilo) in enumerate(series):
        med, lo, hi = [], [], []
        for t in TAMANOS:
            a, b, c = cuartiles(datos[t])
            med.append(b); lo.append(b - a); hi.append(c - b)
        pos = x + (k - (len(series) - 1) / 2) * ancho
        ax.bar(pos, med, ancho, yerr=[lo, hi], capsize=3, label=nombre, **estilo)
        for xp, m, h in zip(pos, med, hi):
            if m == 0:  # una barra de altura 0 no se ve: escribimos el valor
                ax.annotate("0", (xp, m + h), textcoords="offset points", xytext=(0, 3),
                            ha="center", fontsize=8, color="dimgray")
    ax.set_xticks(x, [f"{t}×{t}" for t in TAMANOS])
    ax.set_xlabel("Tamaño del mapa (30 mapas; LLM e híbrido con 3 semillas por mapa)")
    ax.set_ylabel(ylabel)
    ax.set_title(titulo)
    ax.grid(axis="y", alpha=0.25)
    ax.legend(fontsize=8)


def main():
    llm_csv = Path(sys.argv[1]) if len(sys.argv) > 1 else RESULTS / "llm.csv"
    clasico = leer(RESULTS / "classical.csv")
    llm = leer(llm_csv)
    hib = leer(RESULTS / "hybrid.csv")
    abl = leer(RESULTS / "ablation.csv")
    mapas = json.loads((RAIZ / "data" / "mapas.json").read_text(encoding="utf-8"))

    # referencia: cuánto ahorraría la cota si el LLM siempre diera una ruta óptima
    oraculo = {t: [] for t in TAMANOS}
    for m in mapas:
        ruta, _ = astar(m)
        oraculo[m["size"]].append(hibrido(m, [list(c) for c in ruta])["expandidos"])

    FIG.mkdir(exist_ok=True)

    # ---- Figura 1: tiempo total por tamaño --------------------------------
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    barras(ax, [("A* (clásico)", por_tamano(clasico, "time_ms"), {}),
                ("LLM solo", por_tamano(llm, "time_ms"), {}),
                ("Híbrido (LLM + verificador + A*)", por_tamano(hib, "time_ms"), {})],
           "Tiempo total por mapa, incluyendo la consulta al LLM",
           "Milisegundos (mediana, barras = P25–P75)")
    ax.set_yscale("log")
    fig.tight_layout()
    fig.savefig(FIG / "tiempo_total_por_tamano.png", dpi=180)
    plt.close(fig)

    # ---- Figura 2: nodos expandidos con y sin cota -------------------------
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    barras(ax, [("Sin cota (ablación = A*)", por_tamano(abl, "expanded"), {}),
                ("Con la cota del LLM (híbrido)", por_tamano(hib, "expanded"), {}),
                ("Con una ruta óptima como cota (referencia)", oraculo,
                 {"color": "lightgray", "edgecolor": "gray", "hatch": "//"})],
           "Nodos expandidos por A* con y sin la cota del LLM",
           "Nodos expandidos (mediana, barras = P25–P75)")
    fig.tight_layout()
    fig.savefig(FIG / "nodos_con_sin_cota.png", dpi=180)
    plt.close(fig)

    # ---- Duel Scorecard ----------------------------------------------------
    def tasa(filas, col):
        k, n = sum(si(f[col]) for f in filas), len(filas)
        lo, hi = wilson(k, n)
        return f"{k}/{n} = {100 * k / n:.1f} % [{100 * lo:.1f}, {100 * hi:.1f}]"

    def med(filas, col, fmt="{:.2f}"):
        a, b, c = cuartiles([float(f[col]) for f in filas if f[col] not in ("", None)])
        return f"{fmt.format(b)} [{fmt.format(a)}, {fmt.format(c)}]"

    llm_validas = [f for f in llm if si(f["valid"])]
    exceso = [int(float(f["cost"])) - int(f["optimal_cost"]) for f in llm_validas]
    usos_cota = sum(si(f["used_bound"]) for f in hib)
    mejoro = sum(f["source"] == "astar_mejoro_llm" for f in hib)
    confirmada = sum(f["source"] == "llm_confirmada" for f in hib)
    ahorro = [1 - float(h["expanded"]) / float(a["expanded"])
              for h, a in zip(hib, abl) if si(h["used_bound"]) and float(a["expanded"]) > 0]
    motivos = Counter(f.get("category") or f["reason"] for f in llm)

    filas = [
        ("Rutas válidas, IC Wilson 95% (A*: 120 mapas; LLM e híbrido: 360 corridas)", tasa(clasico, "valid"), tasa(llm, "valid"), tasa(hib, "valid")),
        ("Rutas óptimas (IC Wilson 95%)", tasa(clasico, "optimal"), tasa(llm, "optimal"), tasa(hib, "optimal")),
        ("Garantía", "Óptima por construcción (Manhattan admisible)", "Ninguna; depende del verificador",
         "Óptima por construcción; la sugerencia solo cambia el trabajo"),
        ("Tiempo total por corrida, ms (mediana [P25, P75])", med(clasico, "time_ms", "{:.3f}"),
         med(llm, "time_ms", "{:.0f}"), med(hib, "time_ms", "{:.0f}")),
        ("Nodos expandidos (mediana [P25, P75])", med(clasico, "expanded", "{:.0f}"), "—",
         med(hib, "expanded", "{:.0f}")),
        ("Pasos de más en rutas válidas (mediana)", "0",
         f"{np.median(exceso):.0f} (n = {len(exceso)})" if exceso else "—", "0"),
        ("Reproducibilidad", "Determinista", "Temperatura 0.5 y 3 semillas; respuestas en caché",
         "Determinista dado el CSV del LLM"),
        ("Fallos detectables sin BFS", "No aplica (no falló)",
         "Muros, saltos, formato, inicio/meta y error del backend: sí. Ruta más larga: solo con BFS o A*",
         "Todos: el verificador decide si usa la cota y A* certifica el óptimo"),
    ]
    md = ["| Eje | A* (clásico) | LLM solo | Híbrido |", "|---|---|---|---|"]
    md += [f"| {a} | {b} | {c} | {d} |" for a, b, c, d in filas]
    (RESULTS / "scorecard.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print(f"Propuestas del LLM: {llm_csv.name}")
    print("\n".join(md))
    print(f"\nMotivos del LLM: {dict(motivos)}")
    print(f"Híbrido: usó la cota en {usos_cota}/{len(hib)}; ruta del LLM confirmada óptima {confirmada}; "
          f"A* mejoró la ruta del LLM {mejoro}; respaldo clásico {sum(si(f['fallback']) for f in hib)}")
    if ahorro:
        print(f"Ahorro de nodos cuando hubo cota: mediana {np.median(ahorro):.0%} "
              f"[{np.percentile(ahorro, 25):.0%}, {np.percentile(ahorro, 75):.0%}] (n={len(ahorro)})")
    for t in TAMANOS:
        g = [f for f in hib if int(f["size"]) == t]
        ga = [f for f in abl if int(f["size"]) == t]
        gl = [f for f in llm if int(f["size"]) == t]
        print(f"  {t}x{t}: LLM válidas {sum(si(f['valid']) for f in gl)}/{len(gl)}, óptimas "
              f"{sum(si(f['optimal']) for f in gl)}/{len(gl)}; cota usada {sum(si(f['used_bound']) for f in g)}/{len(g)}; "
              f"nodos sin cota {sum(float(f['expanded']) for f in ga):.0f}, con cota {sum(float(f['expanded']) for f in g):.0f}, "
              f"oráculo {sum(oraculo[t])}; LLM mediana {np.median([float(f['time_ms']) for f in gl]) / 1000:.2f} s, "
              f"máx {max(float(f['time_ms']) for f in gl) / 1000:.1f} s; híbrido mediana {np.median([float(f['time_ms']) for f in g]) / 1000:.2f} s")
    print("Figuras en fig/tiempo_total_por_tamano.png y fig/nodos_con_sin_cota.png")


if __name__ == "__main__":
    main()
