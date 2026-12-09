import json
from collections import deque


def vecinos(grid, casilla):
    fila, col = casilla
    movs = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    validos = []

    for df, dc in movs:
        nf = fila + df
        nc = col + dc
        if 0 <= nf < len(grid) and 0 <= nc < len(grid[0]):
            if grid[nf][nc] == 0:
                validos.append((nf, nc))
    return validos


def distancia_bfs(mapa):
    grid = mapa["grid"]
    inicio = tuple(mapa["start"])
    meta = tuple(mapa["goal"])

    cola = deque([(inicio, 0)])
    visitadas = {inicio}

    while cola:
        actual, dist = cola.popleft()
        if actual == meta:
            return dist

        for vecina in vecinos(grid, actual):
            if vecina not in visitadas:
                # marcar antes para no meter repetidos
                visitadas.add(vecina)
                cola.append((vecina, dist + 1))

    return None


if __name__ == "__main__":
    with open("data/mapa_ejemplo.json", encoding="utf-8") as f:
        mapa = json.load(f)

    bloqueado = {"grid": [[0, 1], [1, 0]], "start": [0, 0], "goal": [1, 1]}

    print("Distancia mínima ejemplo:", distancia_bfs(mapa))
    print("Mapa bloqueado:", distancia_bfs(bloqueado))