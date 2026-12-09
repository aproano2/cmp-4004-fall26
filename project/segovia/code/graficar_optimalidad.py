import csv
import sys
from math import sqrt

import matplotlib.pyplot as plt


TAMANOS = (5, 7, 9, 11)


def leer_resultados(archivo):
    grupos = {tamano: [] for tamano in TAMANOS}
    with open(archivo, encoding="utf-8", newline="") as f:
        for fila in csv.DictReader(f):
            es_optima = fila["optimal"].strip().lower() in ("true", "1")
            grupos[int(fila["size"])].append(es_optima)
    return grupos


def wilson(aciertos, total):
    proporcion = aciertos / total
    z = 1.96
    ajuste = z**2 / total
    centro = (proporcion + ajuste / 2) / (1 + ajuste)
    margen = z * sqrt((proporcion * (1 - proporcion) + ajuste / 4) / total)
    margen /= 1 + ajuste
    inferior = max(0, proporcion - (centro - margen))
    superior = max(0, centro + margen - proporcion)
    return proporcion * 100, inferior * 100, superior * 100


if __name__ == "__main__":
    archivos = [("A*", "results/classical.csv")]
    salida = "fig/optimalidad_clasico.png"

    if len(sys.argv) == 3:
        archivos += [("LLM", sys.argv[1]), ("Híbrido", sys.argv[2])]
        salida = "fig/optimalidad_por_tamano.png"
    elif len(sys.argv) != 1:
        raise SystemExit("Pasa los dos CSV en orden: LLM e híbrido")

    plt.figure(figsize=(7, 4))
    offsets = [0] if len(archivos) == 1 else [-0.15, 0, 0.15]
    for (metodo, archivo), offset in zip(archivos, offsets):
        grupos = leer_resultados(archivo)
        intervalos = [wilson(sum(grupos[t]), len(grupos[t])) for t in TAMANOS]
        tasas, inferiores, superiores = zip(*intervalos)
        posiciones = [i + offset for i in range(len(TAMANOS))]
        plt.errorbar(posiciones, tasas, yerr=[inferiores, superiores],
                     fmt="o", capsize=4, label=metodo)

    plt.xticks(range(len(TAMANOS)), [f"{t}×{t}" for t in TAMANOS])
    plt.xlabel("Tamaño del mapa")
    plt.ylabel("Rutas óptimas (%)")
    plt.ylim(0, 105)
    plt.legend()
    plt.tight_layout()
    plt.savefig(salida, dpi=180)
    print("Gráfica guardada en", salida)