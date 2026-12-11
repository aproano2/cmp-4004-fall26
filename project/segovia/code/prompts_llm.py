"""Versiones de prompt para el LLM.
Cada versión recibe un mapa y devuelve el texto que se envía al modelo. Las coordenadas siempre son (fila, columna)
empezando en 0, igual que el verificador. La versión que se usa en la corrida final es PROMPT_FINAL; se
elige con code/probar_prompts.py sobre los mapas piloto y se fija antes decorrer code/benchmark_llm.py.
"""

import json
from pathlib import Path

PROMPT_FINAL = "v3"

SIMBOLOS = {0: ".", 1: "#"}

REGLAS = (
    "Reglas:\n"
    "- Cada paso mueve una casilla arriba, abajo, izquierda o derecha (no diagonal).\n"
    "- No se puede pasar por un muro (#) ni salir de la grilla.\n"
    "- La ruta empieza en S y termina en G.\n"
    "- Queremos la ruta con la menor cantidad de pasos.\n"
)

FORMATO = (
    "Responde SOLO con una lista JSON de coordenadas [fila, columna], "
    "incluyendo el inicio y la meta, por ejemplo [[0,0],[0,1],[1,1]]. "
    "No escribas nada más."
)

def dibujar(mapa, con_indices):
    grid = mapa["grid"]
    inicio = tuple(mapa["start"])
    meta = tuple(mapa["goal"])
    filas = []
    for f, fila in enumerate(grid):
        celdas = []
        for c, valor in enumerate(fila):
            if (f, c) == inicio:
                celdas.append("S")
            elif (f, c) == meta:
                celdas.append("G")
            else:
                celdas.append(SIMBOLOS[valor])
        if con_indices:
            filas.append(f"{f:>2} " + " ".join(f"{x:>2}" for x in celdas))
        else:
            filas.append(" ".join(celdas))
    if con_indices:
        encabezado = "   " + " ".join(f"{c:>2}" for c in range(len(grid[0])))
        filas.insert(0, encabezado)
    return "\n".join(filas)

def lista_muros(mapa):
    muros = [[f, c] for f, fila in enumerate(mapa["grid"])
             for c, valor in enumerate(fila) if valor == 1]
    return json.dumps(muros, separators=(",", ":"))

def encabezado(mapa):
    n = mapa["size"] if "size" in mapa else len(mapa["grid"])
    return (f"Tienes una grilla de {n}x{n}. S es el inicio, G es la meta, "
            f"# es un muro y . es una casilla libre.\n"
            f"Inicio S = {list(mapa['start'])}. Meta G = {list(mapa['goal'])}.\n")

def v1_grilla(mapa):
    #lo mínimo: grilla sin números
    return (encabezado(mapa) + "\n" + dibujar(mapa, False) + "\n\n"
            + REGLAS + "\n" + FORMATO)

def v2_coordenadas(mapa):
    #grilla con números de fila/columna y lista explicita de muros
    return (encabezado(mapa)
            + "Las filas se numeran a la izquierda y las columnas arriba.\n\n"
            + dibujar(mapa, True) + "\n\n"
            + f"Muros [fila, columna]: {lista_muros(mapa)}\n\n"
            + REGLAS + "\n" + FORMATO)

def _ejemplo():
    archivo = Path(__file__).resolve().parents[1] / "data" / "mapa_ejemplo.json"
    mapa = json.loads(archivo.read_text(encoding="utf-8"))
    mapa["size"] = len(mapa["grid"])
    #ruta óptima del mapa de ejemplo (costo 8, confirmado con BFS)
    ruta = [[0, 0], [0, 1], [0, 2], [1, 2], [2, 2], [2, 3], [2, 4], [3, 4], [4, 4]]
    return mapa, ruta

def v3_ejemplo(mapa):
    #v2 con un ejemplo resuelto (few-shot) que no está en los mapas evaluados
    ejemplo, ruta = _ejemplo()
    return ("Ejemplo resuelto.\n" + v2_coordenadas(ejemplo) + "\n"
            + "Respuesta: " + json.dumps(ruta, separators=(",", ":")) + "\n\n"
            + "Ahora resuelve este.\n" + v2_coordenadas(mapa))

def v4_paso_a_paso(mapa):
    #v2 pero le dejamos razonar antes de dar la ruta
    return (encabezado(mapa)
            + "Las filas se numeran a la izquierda y las columnas arriba.\n\n"
            + dibujar(mapa, True) + "\n\n"
            + f"Muros [fila, columna]: {lista_muros(mapa)}\n\n"
            + REGLAS + "\n"
            + "Piensa paso a paso: revisa cada movimiento y que la casilla no "
              "sea un muro. Al final escribe una línea que empiece con "
              "RUTA: seguida de la lista JSON de coordenadas [fila, columna], "
              "incluyendo inicio y meta.")

VERSIONES = {
    "v1": v1_grilla,
    "v2": v2_coordenadas,
    "v3": v3_ejemplo,
    "v4": v4_paso_a_paso,
}

if __name__ == "__main__":
    mapa, _ = _ejemplo()
    for nombre, funcion in VERSIONES.items():
        print("=" * 20, nombre, "=" * 20)
        print(funcion(mapa))
        print()