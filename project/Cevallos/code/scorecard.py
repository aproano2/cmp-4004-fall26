"""Genera las métricas de latencia, estabilidad y fallos del Duel Scorecard."""

from argparse import ArgumentParser
from pathlib import Path
from random import Random
from statistics import median, quantiles

from analizar import leer_corrida, resumir
from experimento import ENFOQUES, guardar_csv


def latencias(muestras):
    """Remuestrea posiciones conservando juntas sus semillas."""
    generador = Random(4004)

    def estadisticos(valores):
        return median(valores), quantiles(valores, n=100, method="inclusive")[94]

    centros = estadisticos([valor for grupo in muestras for valor in grupo])
    replicas = [
        estadisticos([valor for grupo in generador.choices(muestras, k=len(muestras))
                      for valor in grupo])
        for _ in range(2000)
    ]
    for indice, metrica in enumerate(("latencia_mediana_s", "latencia_p95_s")):
        ordenadas = sorted(replica[indice] for replica in replicas)
        yield metrica, centros[indice], ordenadas[49], ordenadas[1949]


def principal():
    argumentos = ArgumentParser(description=__doc__)
    argumentos.add_argument("corridas", type=Path)
    argumentos.add_argument("--salida", type=Path, default=Path("results/scorecard.csv"))
    opciones = argumentos.parse_args()
    pares, _, _ = leer_corrida(opciones.corridas, permitir_parcial=False)
    filas = []

    def agregar(enfoque, metrica, valor, inferior, superior, posiciones, ejecuciones):
        filas.append({
            "enfoque": enfoque, "metrica": metrica, "valor": valor,
            "ic95_inferior": inferior, "ic95_superior": superior,
            "posiciones": posiciones, "ejecuciones": ejecuciones,
        })

    for enfoque in ENFOQUES:
        salidas = {}
        tiempos = {}
        for par in pares:
            fila = par[enfoque]
            identificador = fila["id"]
            salidas.setdefault(identificador, set()).add(fila["jugada"])
            if fila["segundos_total"]:
                tiempos.setdefault(identificador, []).append(float(fila["segundos_total"]))
        estabilidad = resumir(
            [(identificador, 100 * (len(jugadas) == 1))
             for identificador, jugadas in salidas.items()],
            2000,
        )
        agregar(enfoque, "salida_estable_pct", estabilidad.media,
                estabilidad.ic95_inferior, estabilidad.ic95_superior, len(salidas), len(pares))
        grupos = list(tiempos.values())
        if sum(map(len, grupos)) >= 2:
            for metrica, centro, inferior, superior in latencias(grupos):
                agregar(enfoque, metrica, centro, inferior, superior,
                        len(grupos), sum(map(len, grupos)))

    empeora = resumir([
        (par["clasico"]["id"], 100 * (int(par["hibrido"]["nodos"]) > int(par["clasico"]["nodos"])))
        for par in pares
    ], 2000)
    agregar("hibrido", "aumento_nodos_pct", empeora.media,
            empeora.ic95_inferior, empeora.ic95_superior,
            empeora.posiciones, empeora.ejecuciones)
    guardar_csv(opciones.salida, filas, list(filas[0]))


if __name__ == "__main__":
    principal()
