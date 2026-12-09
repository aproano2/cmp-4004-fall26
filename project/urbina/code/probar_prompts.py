"""Compara las versiones de prompt en los mapas piloto.

Uso (desde la raíz del proyecto):
    python code/probar_prompts.py
    python code/probar_prompts.py --backend echo   # solo para probar el código
"""

import argparse
import csv
import json
from collections import defaultdict

from prompts_llm import VERSIONES
from rutas_llm import COLUMNAS, consultar, crear_llm

SEMILLA_PILOTO_LLM = 1

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--backend", default="ollama")
    parser.add_argument("--temperature", type=float, default=0.5)
    args = parser.parse_args()

    with open("data/mapas_piloto.json", encoding="utf-8") as f:
        mapas = json.load(f)

    llm = crear_llm(args.backend, args.temperature)
    filas = []
    total = len(VERSIONES) * len(mapas)
    for version in VERSIONES:
        for mapa in mapas:
            fila = consultar(llm, mapa, version, SEMILLA_PILOTO_LLM)
            filas.append(fila)
            print(f"[{len(filas):>3}/{total}] {version} {mapa['id']:<18} "
                  f"{fila['category']:<22} {float(fila['time_ms']) / 1000:6.1f} s")

    with open("results/llm_prompts_piloto.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNAS)
        writer.writeheader()
        writer.writerows(filas)

    resumen = defaultdict(lambda: {"n": 0, "validas": 0, "optimas": 0, "ms": 0.0})
    for fila in filas:
        r = resumen[fila["prompt_version"]]
        r["n"] += 1
        r["validas"] += fila["valid"]
        r["optimas"] += fila["optimal"]
        r["ms"] += float(fila["time_ms"])

    print("\nversión  válidas  óptimas  tiempo medio (s)")
    for version, r in resumen.items():
        print(f"{version:<8} {r['validas']:>3}/{r['n']:<4} {r['optimas']:>3}/{r['n']:<4} "
              f"{r['ms'] / r['n'] / 1000:10.1f}")
    print("\nCSV guardado en results/llm_prompts_piloto.csv")
    print("Elige la versión con más rutas válidas (en empate, la más rápida) y "
          "fíjala en PROMPT_FINAL de code/prompts_llm.py.")