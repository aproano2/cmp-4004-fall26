"""Mapas piloto para elegir el prompt.

Usan la semilla 99, que no está entre las de evaluación (11, 22, 33), para no
ajustar el prompt con los mismos mapas que después se comparan. Se generan
igual que en generar_mapas.py: 25 % de muros e inicio y meta en esquinas.
"""

import json
from random import Random

from bfs import distancia_bfs

SEMILLA_PILOTO = 99
TAMANOS_PILOTO = (5, 7, 9, 11)
MAPAS_POR_TAMANO = 2

def generar_piloto():
    with open("data/mapas.json", encoding="utf-8") as f:
        evaluados = {json.dumps(m["grid"]) for m in json.load(f)}

    rng = Random(SEMILLA_PILOTO)
    mapas = []
    for tamano in TAMANOS_PILOTO:
        casillas = [(f, c) for f in range(tamano) for c in range(tamano)]
        disponibles = casillas[1:-1]
        numero = 1
        while numero <= MAPAS_POR_TAMANO:
            grid = [[0] * tamano for _ in range(tamano)]
            for f, c in rng.sample(disponibles, len(disponibles) // 4):
                grid[f][c] = 1
            mapa = {
                "id": f"piloto_{tamano}x{tamano}_{numero:02d}",
                "size": tamano,
                "seed": SEMILLA_PILOTO,
                "grid": grid,
                "start": [0, 0],
                "goal": [tamano - 1, tamano - 1],
            }
            costo = distancia_bfs(mapa)
            #sin solución o repetido con un mapa de evaluación: se descarta
            if costo is None or json.dumps(grid) in evaluados:
                continue
            mapa["optimal_cost"] = costo
            mapas.append(mapa)
            numero += 1
    return mapas

if __name__ == "__main__":
    mapas = generar_piloto()
    with open("data/mapas_piloto.json", "w", encoding="utf-8") as f:
        json.dump(mapas, f, indent=2)
    print(f"{len(mapas)} mapas piloto guardados en data/mapas_piloto.json")
