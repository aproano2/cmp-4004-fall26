"""Corrida final del LLM sobre los 120 mapas con tres semillas.
Todas las respuestas quedan en .llm_cache/. Si la corrida se corta, al volver a lanzarla las respuestas ya 
guardadas salen de la caché y solo se consultan las que faltan. Desde un clon limpio con la caché incluida, este comando
regenera results/llm.csv sin llamar al modelo.
"""

import argparse
import csv
import json
from collections import Counter

from prompts_llm import PROMPT_FINAL
from rutas_llm import CATEGORIAS, COLUMNAS, consultar, crear_llm

SEMILLAS_LLM = (1, 2, 3)
TEMPERATURA = 0.5

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--backend", default="ollama")
    parser.add_argument("--out", default="results/llm.csv")
    args = parser.parse_args()

    if PROMPT_FINAL is None:
        raise SystemExit("Primero corre code/probar_prompts.py y fija PROMPT_FINAL "
                         "en code/prompts_llm.py.")

    with open("data/mapas.json", encoding="utf-8") as f:
        mapas = json.load(f)

    llm = crear_llm(args.backend, TEMPERATURA)
    total = len(SEMILLAS_LLM) * len(mapas)
    conteo = Counter()
    n = 0
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNAS)
        writer.writeheader()
        for semilla in SEMILLAS_LLM:
            for mapa in mapas:
                fila = consultar(llm, mapa, PROMPT_FINAL, semilla)
                writer.writerow(fila)
                f.flush()  #si se corta lo escrito queda en el CSV
                conteo[fila["category"]] += 1
                n += 1
                origen = "caché" if fila["cached"] else f"{float(fila['wall_ms']) / 1000:5.1f} s"
                print(f"[{n:>3}/{total}] semilla {semilla} {mapa['id']:<14} "
                      f"{origen:>8}  {fila['category']}")

    print(f"\nPrompt: {PROMPT_FINAL}  Modelo: {llm.model}  Temperatura: {TEMPERATURA}")
    for categoria in CATEGORIAS:
        if conteo[categoria]:
            print(f"  {categoria:<24} {conteo[categoria]:>4}")
    validas = conteo["óptima"] + conteo["válida pero más larga"]
    print(f"Rutas válidas: {validas}/{total}   Óptimas: {conteo['óptima']}/{total}")
    print(f"Consultas reales al modelo: {llm.calls_made}")
    print(f"CSV guardado en {args.out}")