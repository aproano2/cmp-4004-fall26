import json
from random import Random

from bfs import distancia_bfs


TAMANOS = (5, 7, 9, 11)
SEMILLAS = (11, 22, 33)


def generar_mapas():
    mapas = []

    for tamano in TAMANOS:
        inicio = (0, 0)
        meta = (tamano - 1, tamano - 1)
        casillas = [(f, c) for f in range(tamano) for c in range(tamano)]
        disponibles = casillas[1:-1]
        cantidad_muros = len(disponibles) // 4
        usados = set()

        for semilla in SEMILLAS:
            rng = Random(semilla)
            numero = 1
            while numero <= 10:
                muros = frozenset(rng.sample(disponibles, cantidad_muros))
                if muros in usados:
                    continue

                grid = [[0] * tamano for _ in range(tamano)]
                for fila, col in muros:
                    grid[fila][col] = 1

                mapa = {
                    "id": f"{tamano}x{tamano}_s{semilla}_{numero:02d}",
                    "size": tamano,
                    "seed": semilla,
                    "grid": grid,
                    "start": inicio,
                    "goal": meta,
                }
                # guardar solo mapas con solución confirmada por BFS
                costo = distancia_bfs(mapa)
                if costo is None:
                    continue

                mapa["optimal_cost"] = costo
                mapas.append(mapa)
                usados.add(muros)
                numero += 1

    return mapas


if __name__ == "__main__":
    mapas = generar_mapas()
    with open("data/mapas.json", "w", encoding="utf-8") as archivo:
        json.dump(mapas, archivo, indent=2)

    for tamano in TAMANOS:
        costos = [mapa["optimal_cost"] for mapa in mapas if mapa["size"] == tamano]
        print(f"{tamano}x{tamano}: {len(costos)} mapas, costos de {min(costos)} a {max(costos)}")

    print(f"Total: {len(mapas)} mapas en data/mapas.json")