"""Genera results/resumen.md con todas las tablas que cita el REPORT.

Solo lee los CSV crudos; ningún número del reporte se escribe a mano.
"""
import csv
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import mannwhitneyu

RAIZ = Path(__file__).resolve().parents[1]
RES = RAIZ / "results"
ORDEN = ["ga", "sa", "pso", "abc", "aco", "aleatoria", "hill_climbing", "nn_2opt"]


def leer(nombre):
    with open(RES / nombre, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def fmt(v):
    if 100 <= abs(v) < 1e4:
        return f"{v:.1f}"
    return "0" if v == 0 else (f"{v:.3g}" if abs(v) >= 1e-3 else f"{v:.1e}")


def principal(out):
    rows = leer("finales.csv")
    g, t = defaultdict(list), defaultdict(list)
    for r in rows:
        k = (r["problema"], int(r["tamano"]))
        g[k, r["algoritmo"]].append(float(r["mejor_valor"]))
        t[r["algoritmo"]].append(float(r["tiempo_s"]))
    problemas = sorted({k for k, _ in g}, key=lambda k: (k[0], k[1]))
    mejor = {k: min(min(v) for (kk, a), v in g.items() if kk == k) for k in problemas}
    out.append("## Tabla compacta: mediana de 10 semillas (en negrita la mejor de cada fila; — = no aplica)\n")
    out.append("| problema | " + " | ".join(ORDEN) + " |\n|---|" + "---|" * len(ORDEN))
    for k in problemas:
        meds = {a: np.median(g[k, a]) for a in ORDEN if (k, a) in g}
        m0 = min(meds.values())
        cel = [("**" + fmt(meds[a]) + "**" if meds[a] <= m0 * (1 + 1e-9) else fmt(meds[a]))
               if a in meds else "—" for a in ORDEN]
        out.append(f"| {k[0]} {k[1]} | " + " | ".join(cel) + " |")
    out.append("")
    out.append("## Comparación principal (mediana [Q1, Q3] de 10 semillas; media ± desv.)\n")
    for k in problemas:
        out.append(f"### {k[0]} {k[1]}\n\n| método | mediana [Q1, Q3] | media ± desv. | éxitos |\n|---|---|---|---|")
        algs = sorted((a for kk, a in g if kk == k), key=lambda a: np.median(g[k, a]))
        for a in algs:
            v = np.array(g[k, a])
            q1, m, q3 = np.percentile(v, [25, 50, 75])
            ex = int(np.sum(v <= 1e-6)) if k[0] != "tsp" else int(np.sum(v <= mejor[k] * 1.001))
            out.append(f"| {a} | {fmt(m)} [{fmt(q1)}, {fmt(q3)}] | {fmt(v.mean())} ± {fmt(v.std(ddof=1))} | {ex}/10 |")
        out.append("")
    out.append("Éxito: valor ≤ 1e-6 en continuo (óptimo 0); en TSP, a ≤ 0.1 % del mejor tour "
               "visto en todas las corridas (no tenemos el óptimo demostrado).\n")
    out.append("| método | tiempo mediano por corrida (s) | p95 (s) |\n|---|---|---|")
    for a in ORDEN:
        out.append(f"| {a} | {np.median(t[a]):.2f} | {np.percentile(t[a], 95):.2f} |")
    out.append("")
    # ¿La búsqueda aleatoria es competitiva? Ranking por mediana.
    out.append("### Posición de las baselines (1 = mejor mediana)\n\n| problema | aleatoria | heurística |\n|---|---|---|")
    for k in problemas:
        algs = sorted((a for kk, a in g if kk == k), key=lambda a: np.median(g[k, a]))
        h = "nn_2opt" if k[0] == "tsp" else "hill_climbing"
        out.append(f"| {k[0]} {k[1]} | {algs.index('aleatoria') + 1}/{len(algs)} | {algs.index(h) + 1}/{len(algs)} |")
    out.append("")


def pruebas(out):
    """Mann-Whitney (dos colas) entre el ganador de cada problema y los demás."""
    g = defaultdict(list)
    for r in leer("finales.csv"):
        g[(r["problema"], int(r["tamano"])), r["algoritmo"]].append(float(r["mejor_valor"]))
    problemas = sorted({k for k, _ in g})
    out.append("## Pruebas de Mann-Whitney (dos colas, 10 contra 10 semillas)\n")
    out.append("p del ganador por mediana contra el segundo, y de la baseline heurística contra "
               "la mejor metaheurística. p < 0.05 = diferencia significativa.\n")
    out.append("| problema | ganador | segundo | p | baseline heurística vs mejor metaheurística | p |\n|---|---|---|---|---|---|")
    for k in problemas:
        algs = sorted((a for kk, a in g if kk == k), key=lambda a: np.median(g[k, a]))
        def p(a, b):
            if np.array_equal(np.sort(g[k, a]), np.sort(g[k, b])):
                return "1 (idénticos)"
            return f"{mannwhitneyu(g[k, a], g[k, b], alternative='two-sided').pvalue:.2g}"
        h = "nn_2opt" if k[0] == "tsp" else "hill_climbing"
        meta = [a for a in algs if a not in ("aleatoria", "hill_climbing", "nn_2opt")][0]
        out.append(f"| {k[0]} {k[1]} | {algs[0]} | {algs[1]} | {p(algs[0], algs[1])} | "
                   f"{h} vs {meta} | {p(h, meta)} |")
    out.append("")


def anova_hiper(out):
    """Porcentaje de la varianza de log10(f) que explica cada factor (ANOVA de dos vías)."""
    filas = leer("hiper_ga.csv")
    out.append("## Estudio de hiperparámetros: qué parte de la varianza explica cada factor\n")
    out.append("ANOVA de dos vías con réplicas sobre log10(valor + 1e-12), 5 semillas por celda.\n")
    out.append("| problema | población | mutación | interacción | ruido entre semillas |\n|---|---|---|---|---|")
    for prob in sorted({r["problema"] for r in filas}):
        sub = [r for r in filas if r["problema"] == prob]
        pops = sorted({r["pop"] for r in sub}, key=float)
        muts = sorted({r["pmut"] for r in sub}, key=float)
        y = np.array([[[np.log10(float(r["mejor_valor"]) + 1e-12) for r in sub
                        if r["pop"] == a and r["pmut"] == b] for b in muts] for a in pops])
        m = y.mean()
        ss_t = ((y - m) ** 2).sum()
        n = y.shape[2]
        ss_a = n * len(muts) * ((y.mean(axis=(1, 2)) - m) ** 2).sum()
        ss_b = n * len(pops) * ((y.mean(axis=(0, 2)) - m) ** 2).sum()
        ss_e = ((y - y.mean(axis=2, keepdims=True)) ** 2).sum()
        ss_ab = ss_t - ss_a - ss_b - ss_e
        out.append(f"| {prob} | " + " | ".join(f"{100 * v / ss_t:.0f} %" for v in (ss_a, ss_b, ss_ab, ss_e)) + " |")
    out.append("")


def escalado(out):
    if not (RES / "escalado.csv").exists():
        return
    g, t = defaultdict(list), defaultdict(list)
    filas = leer("escalado.csv")
    mejor = defaultdict(lambda: float("inf"))
    for r in filas:
        mejor[int(r["n"]), int(r["instancia"])] = min(mejor[int(r["n"]), int(r["instancia"])], float(r["largo"]))
    for r in filas:
        n, k = int(r["n"]), int(r["instancia"])
        g[r["metodo"], n].append(100 * (float(r["largo"]) / mejor[n, k] - 1))
        t[r["metodo"], n].append(float(r["tiempo_s"]))
    tam = sorted({n for _, n in g})
    metodos = sorted({m for m, _ in g}, key=lambda m: np.median(g[m, tam[-1]]))
    out.append("## Escalado en TSP: 4 tamaños × 10 instancias (presupuesto 1 000 × n)\n")
    out.append("Brecha (%) contra el mejor tour visto en cada instancia: mediana [Q1, Q3]. "
               "Las construcciones (vecino más cercano y las heurísticas del brazo LLM) no hacen búsqueda.\n")
    out.append("| método | " + " | ".join(f"n = {n}" for n in tam) + f" | tiempo mediano n = {tam[-1]} (s) |\n|---|" + "---|" * (len(tam) + 1))
    for m in metodos:
        cel = []
        for n in tam:
            q1, md, q3 = np.percentile(g[m, n], [25, 50, 75])
            cel.append(f"{md:.1f} [{q1:.1f}, {q3:.1f}]")
        out.append(f"| {m} | " + " | ".join(cel) + f" | {np.median(t[m, tam[-1]]):.2f} |")
    out.append("")


def rotacion(out):
    if not (RES / "rotacion.csv").exists():
        return
    g = defaultdict(list)
    for r in leer("rotacion.csv"):
        g[r["algoritmo"], r["variante"]].append(float(r["mejor_valor"]))
    out.append("## Rastrigin 10 original, rotada y desplazada (100 000 evaluaciones, 10 semillas)\n")
    out.append("| método | original | rotada | desplazada |\n|---|---|---|---|")
    for a in ["abc", "ga", "pso", "sa", "hill_climbing", "aleatoria"]:
        cel = []
        for v in ("original", "rotada", "desplazada"):
            q1, m, q3 = np.percentile(g[a, v], [25, 50, 75])
            cel.append(f"{fmt(m)} [{fmt(q1)}, {fmt(q3)}]")
        out.append(f"| {a} | " + " | ".join(cel) + " |")
    out.append("")


def llm(out):
    if not (RES / "llm_comparacion.csv").exists():
        return
    comp = leer("llm_comparacion.csv")
    out.append("## Brazo LLM (opción A): 40 heurísticas candidatas por corrida, 10 semillas\n")
    out.append("Largo medio de tour (menor es mejor). Entrenamiento: 5 instancias n=30. "
               "Validación: 10 instancias n=50 no vistas. Benchmark: las 3 instancias del duelo.\n")
    out.append("| brazo | entrenamiento | validación | TSP 20 | TSP 30 | TSP 50 |\n|---|---|---|---|---|---|")
    for brazo in ("funsearch_llm", "ga_parametrico", "aleatoria_parametrica", "vecino_cercano"):
        filas = [r for r in comp if r["brazo"] == brazo]
        cel = []
        for c in ("entrenamiento", "validacion", "tsp20", "tsp30", "tsp50"):
            v = np.array([float(r[c]) for r in filas])
            q1, m, q3 = np.percentile(v, [25, 50, 75])
            cel.append(f"{m:.1f}" if len(v) == 1 else f"{m:.1f} [{q1:.1f}, {q3:.1f}]")
        out.append(f"| {brazo} | " + " | ".join(cel) + " |")
    out.append("")
    nn = float([r for r in comp if r["brazo"] == "vecino_cercano"][0]["entrenamiento"])
    fs = [float(r["entrenamiento"]) for r in comp if r["brazo"] == "funsearch_llm"]
    out.append(f"Corridas del LLM que mejoraron al vecino más cercano en entrenamiento: "
               f"{sum(v < nn - 1e-9 for v in fs)}/{len(fs)}.\n")
    cand = [r for r in leer("llm_candidatos.csv") if r["llamada"] != "0"]
    c = Counter(r["estado"] for r in cand)
    n = len(cand)
    out.append(f"### Tasa de compilación y fallos ({n} programas generados)\n\n| estado | n | % |\n|---|---|---|")
    for e, k in c.most_common():
        out.append(f"| {e} | {k} | {100 * k / n:.1f} % |")
    validos = [float(r["puntaje"]) for r in cand if r["estado"] == "ok"]
    out.append(f"\nProgramas válidos que superan al vecino más cercano: "
               f"{sum(v < nn - 1e-9 for v in validos)}/{len(validos)}.\n")
    te = sum(int(r["tokens_entrada"]) for r in cand)
    ts = sum(int(r["tokens_salida"]) for r in cand)
    tt = sum(float(r["tiempo_s"]) for r in cand)
    out.append(f"### Costo\n\nTokens de entrada: {te} · tokens de salida: {ts} · "
               f"tiempo de generación: {tt:.0f} s ({tt / n:.1f} s por llamada, mediana "
               f"{np.median([float(r['tiempo_s']) for r in cand]):.1f} s). "
               f"Por corrida: {(te + ts) / 10:.0f} tokens y {tt / 10:.0f} s de LLM.\n")


if __name__ == "__main__":
    out = ["# Resumen numérico del HW3 (generado por code/resumen.py)\n"]
    principal(out)
    pruebas(out)
    anova_hiper(out)
    escalado(out)
    rotacion(out)
    llm(out)
    (RES / "resumen.md").write_text("\n".join(out), encoding="utf-8")
    print("listo: results/resumen.md")
