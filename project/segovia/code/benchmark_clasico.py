import csv
import json
from time import perf_counter

from astar import astar
from verificador import validar_ruta


if __name__ == "__main__":
    with open("data/mapas.json", encoding="utf-8") as archivo:
        mapas = json.load(archivo)

    validas = 0
    optimas = 0
    with open("results/classical.csv", "w", newline="", encoding="utf-8") as archivo:
        writer = csv.writer(archivo)
        writer.writerow([
            "id", "size", "seed", "method", "valid", "optimal",
            "cost", "optimal_cost", "expanded", "time_ms", "reason",
        ])

        for mapa in mapas:
            inicio = perf_counter()
            ruta, expandidos = astar(mapa)
            tiempo_ms = (perf_counter() - inicio) * 1000

            # la verificación se hace fuera de la medición
            if ruta is None:
                valida, costo, motivo = False, None, "sin ruta"
            else:
                valida, costo, motivo = validar_ruta(mapa, ruta)

            optimal = valida and costo == mapa["optimal_cost"]
            if valida and not optimal:
                motivo = "costo distinto al de BFS"

            writer.writerow([
                mapa["id"], mapa["size"], mapa["seed"], "astar",
                valida, optimal, costo, mapa["optimal_cost"],
                expandidos, f"{tiempo_ms:.6f}", motivo,
            ])
            validas += valida
            optimas += optimal

    print(f"Mapas evaluados: {len(mapas)}")
    print(f"Rutas válidas: {validas}/{len(mapas)}")
    print(f"Rutas óptimas: {optimas}/{len(mapas)}")
    print("CSV guardado en results/classical.csv")