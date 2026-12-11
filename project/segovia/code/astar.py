import json
from heapq import heappop, heappush

from bfs import distancia_bfs, vecinos
from verificador import validar_ruta


def manhattan(casilla, meta):
    return abs(casilla[0] - meta[0]) + abs(casilla[1] - meta[1])


def astar(mapa):
    grid = mapa["grid"]
    inicio = tuple(mapa["start"])
    meta = tuple(mapa["goal"])
    pendientes = [(manhattan(inicio, meta), 0, inicio)]
    costos = {inicio: 0}
    padres = {inicio: None}
    expandidos = 0

    while pendientes:
        _, costo, actual = heappop(pendientes)
        # puede quedar una entrada vieja si encontramos una ruta más corta
        if costo != costos[actual]:
            continue

        if actual == meta:
            ruta = []
            while actual is not None:
                ruta.append(actual)
                actual = padres[actual]
            return ruta[::-1], expandidos

        expandidos += 1
        nuevo_costo = costo + 1
        for vecina in vecinos(grid, actual):
            if nuevo_costo >= costos.get(vecina, float("inf")):
                continue
            costos[vecina] = nuevo_costo
            padres[vecina] = actual
            prioridad = nuevo_costo + manhattan(vecina, meta)
            heappush(pendientes, (prioridad, nuevo_costo, vecina))

    return None, expandidos


if __name__ == "__main__":
    with open("data/mapa_ejemplo.json", encoding="utf-8") as f:
        mapa = json.load(f)

    ruta, expandidos = astar(mapa)
    print("Ruta A*:", ruta)
    print("Verificación:", validar_ruta(mapa, ruta))
    print("Distancia mínima BFS:", distancia_bfs(mapa))
    print("Nodos expandidos:", expandidos)