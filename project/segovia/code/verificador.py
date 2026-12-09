import json
from pathlib import Path


def validar_ruta(mapa, ruta):
    grid = mapa["grid"]
    inicio = tuple(mapa["start"])
    meta = tuple(mapa["goal"])
    if not isinstance(ruta, (list, tuple)):
        return False, None, "formato de ruta inválido"
    if not ruta:
        return False, None, "ruta vacía"

    anterior = None
    for casilla in ruta:
        # aceptar listas del JSON y tuplas de los algoritmos
        if not isinstance(casilla, (list, tuple)) or len(casilla) != 2:
            return False, None, "coordenada inválida"
        fila, columna = casilla
        if not isinstance(fila, int) or not isinstance(columna, int):
            return False, None, "coordenada inválida"
        if not (0 <= fila < len(grid) and 0 <= columna < len(grid[fila])):
            return False, None, "fuera de rango"
        if grid[fila][columna] == 1:
            return False, None, "choca con muro"

        if anterior is not None:
            fila_anterior, columna_anterior = anterior
            distancia = abs(fila - fila_anterior) + abs(columna - columna_anterior)
            if distancia != 1:
                return False, None, "movimiento inválido"
        anterior = (fila, columna)

    if tuple(ruta[0]) != inicio:
        return False, None, "inicio incorrecto"
    if anterior != meta:
        return False, None, "no llega a la meta"
    return True, len(ruta) - 1, "ok"


if __name__ == "__main__":
    archivo = Path(__file__).resolve().parents[1] / "data" / "mapa_ejemplo.json"
    mapa = json.loads(archivo.read_text(encoding="utf-8"))
    ruta = [[0, 0], [0, 1], [0, 2], [1, 2], [2, 2], [2, 3], [2, 4], [3, 4], [4, 4]]

    print("Ruta válida", validar_ruta(mapa, ruta))
    print("Diagonal", validar_ruta(mapa, [[0, 0], [0, 1], [1, 2]]))
    print("Muro", validar_ruta(mapa, [[0, 0], [1, 0]]))
    print("Ruta incompleta", validar_ruta(mapa, ruta[:-1]))