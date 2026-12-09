"""Números del LLM para el informe, con barras de error.
"""
import csv
import statistics
import sys

from graficar_optimalidad import TAMANOS, wilson
from rutas_llm import CATEGORIAS, DETECTABLE_SIN_BFS

def pct_wilson(aciertos, n):
    p, bajo, alto = wilson(aciertos, n)
    return f"{p:.1f} % [{p - bajo:.1f}, {p + alto:.1f}]"

def media_ic(valores):
    media = statistics.mean(valores)
    if len(valores) < 2:
        return f"{media:.2f}"
    margen = 1.96 * statistics.stdev(valores) / len(valores) ** 0.5
    return f"{media:.2f} ± {margen:.2f}"

def por_semilla(filas, columna):
    #tasa de cada semilla del LLM para ver cuánto varía entre corridas
    semillas = sorted({f["llm_seed"] for f in filas})
    tasas = [100 * statistics.mean(f[columna] == "True" for f in filas if f["llm_seed"] == s)
             for s in semillas]
    if len(tasas) < 2:
        return f"{tasas[0]:.1f}"
    return f"{statistics.mean(tasas):.1f} ± {statistics.stdev(tasas):.1f}"

if __name__ == "__main__":
    archivo = sys.argv[1] if len(sys.argv) > 1 else "results/llm.csv"
    with open(archivo, encoding="utf-8", newline="") as f:
        filas = list(csv.DictReader(f))

    lineas = [
        f"Fuente: `{archivo}` — {len(filas)} corridas, prompt "
        f"{filas[0]['prompt_version']}, modelo {filas[0]['model']}, "
        f"temperatura {filas[0]['temperature']}, semillas "
        f"{', '.join(sorted({f['llm_seed'] for f in filas}))}.",
        "",
        "### LLM por tamaño",
        "",
        "Válidas y óptimas: % con IC de Wilson 95 %. Entre semillas: media ± desviación "
        "estándar de las tres corridas. Tiempo y pasos extra: media ± IC 95 %.",
        "",
        "| Tamaño | n | Válidas | Óptimas | Válidas entre semillas | Tiempo por consulta (s) | Pasos extra (válidas no óptimas) |",
        "|---|---|---|---|---|---|---|",
    ]
    for t in TAMANOS + ("Todos",):
        grupo = filas if t == "Todos" else [f for f in filas if int(f["size"]) == t]
        n = len(grupo)
        validas = sum(f["valid"] == "True" for f in grupo)
        optimas = sum(f["optimal"] == "True" for f in grupo)
        tiempos = [float(f["time_ms"]) / 1000 for f in grupo]
        extra = [int(f["cost"]) - int(f["optimal_cost"]) for f in grupo
                 if f["valid"] == "True" and f["optimal"] != "True"]
        nombre = t if t == "Todos" else f"{t}×{t}"
        lineas.append(
            f"| {nombre} | {n} | {pct_wilson(validas, n)} | {pct_wilson(optimas, n)} | "
            f"{por_semilla(grupo, 'valid')} | {media_ic(tiempos)} | "
            f"{media_ic(extra) if extra else '—'} (n={len(extra)}) |")

    lineas += [
        "",
        "### Taxonomía de fallos del LLM",
        "",
        "| Categoría | Corridas | % | ¿Se detecta sin BFS? |",
        "|---|---|---|---|",
    ]
    for c in CATEGORIAS:
        k = sum(f["category"] == c for f in filas)
        if k:
            detectable = "—" if c == "óptima" else ("Sí" if DETECTABLE_SIN_BFS[c] else "**No**")
            lineas.append(f"| {c} | {k} | {100 * k / len(filas):.1f} % | {detectable} |")

    texto = "\n".join(lineas) + "\n"
    with open("results/llm_resumen.md", "w", encoding="utf-8") as f:
        f.write(texto)
    print(texto)
    print("Guardado en results/llm_resumen.md")