"""Las dos figuras del LLM.
Uso (desde la raíz):  python code/graficar_llm.py
    fig/llm_validas_por_tamano.png    rutas válidas y óptimas por tamaño, IC de Wilson 95 %
    fig/llm_fallos_por_categoria.png  % de corridas en cada categoría, por tamaño
"""

import csv
import sys

import matplotlib.pyplot as plt

from graficar_optimalidad import TAMANOS, wilson
from rutas_llm import CATEGORIAS

def leer(archivo):
    with open(archivo, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))

def figura_validas(filas, salida):
    plt.figure(figsize=(7, 4))
    series = [("Rutas válidas", "valid", "o", -0.1), ("Rutas óptimas", "optimal", "s", 0.1)]
    for etiqueta, columna, marcador, offset in series:
        intervalos = []
        for t in TAMANOS:
            grupo = [f[columna] == "True" for f in filas if int(f["size"]) == t]
            intervalos.append(wilson(sum(grupo), len(grupo)))
        tasas, inferiores, superiores = zip(*intervalos)
        plt.errorbar([i + offset for i in range(len(TAMANOS))], tasas,
                     yerr=[inferiores, superiores], fmt=marcador, markersize=7,
                     capsize=4, linewidth=1.5, label=etiqueta)
    n = len(filas) // len(TAMANOS)
    plt.xticks(range(len(TAMANOS)), [f"{t}×{t}" for t in TAMANOS])
    plt.xlabel("Tamaño del mapa")
    plt.ylabel("% de corridas")
    plt.title(f"LLM: rutas válidas y óptimas (n = {n} por tamaño, IC Wilson 95 %)", fontsize=10)
    plt.ylim(-3, 105)
    plt.grid(axis="y", alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(salida, dpi=180)
    plt.close()

def figura_fallos(filas, salida):
    presentes = [c for c in CATEGORIAS if any(f["category"] == c for f in filas)]
    matriz = []
    for c in presentes:
        fila_matriz = []
        for t in TAMANOS:
            grupo = [f for f in filas if int(f["size"]) == t]
            fila_matriz.append(100 * sum(f["category"] == c for f in grupo) / len(grupo))
        matriz.append(fila_matriz)

    fig, ax = plt.subplots(figsize=(7, 0.45 * len(presentes) + 1.6))
    imagen = ax.imshow(matriz, cmap="Blues", vmin=0, vmax=100, aspect="auto")
    for i, fila_matriz in enumerate(matriz):
        for j, valor in enumerate(fila_matriz):
            color = "white" if valor > 55 else "black"
            ax.text(j, i, f"{valor:.0f}%", ha="center", va="center", fontsize=9, color=color)
    #el único fallo que el verificador no detecta solo
    etiquetas = [c + "  (silencioso)" if c == "válida pero más larga" else c for c in presentes]
    ax.set_yticks(range(len(presentes)), etiquetas)
    ax.set_xticks(range(len(TAMANOS)), [f"{t}×{t}" for t in TAMANOS])
    ax.set_xlabel("Tamaño del mapa")
    ax.set_title("LLM: resultado de cada corrida por categoría (% del tamaño)", fontsize=10)
    fig.colorbar(imagen, ax=ax, label="% de corridas")
    fig.tight_layout()
    fig.savefig(salida, dpi=180)
    plt.close(fig)

if __name__ == "__main__":
    archivo = sys.argv[1] if len(sys.argv) > 1 else "results/llm.csv"
    filas = leer(archivo)
    figura_validas(filas, "fig/llm_validas_por_tamano.png")
    figura_fallos(filas, "fig/llm_fallos_por_categoria.png")
    print("Figuras guardadas en fig/llm_validas_por_tamano.png y fig/llm_fallos_por_categoria.png")