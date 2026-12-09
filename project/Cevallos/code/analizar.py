"""Calcula intervalos y genera cinco figuras a partir de una corrida de Nim."""

from argparse import ArgumentParser
from collections import defaultdict
import csv
from dataclasses import asdict, dataclass
from pathlib import Path
from random import Random
from statistics import fmean

from experimento import ENFOQUES, guardar_csv

NOMBRES = {"clasico": "Clásico", "llm_puro": "LLM puro", "hibrido": "Híbrido"}
COLORES = {"clasico": "#245982", "llm_puro": "#89611c", "hibrido": "#08766c"}
INCIDENCIAS = {
    "error_consulta": "Error de consulta",
    "formato_invalido": "Formato inválido",
    "jugada_ilegal": "Jugada ilegal",
    "orden_invalido": "Orden inválido",
    "jugada_suboptima": "Jugada subóptima",
    "valor_incorrecto": "Valor incorrecto",
}


@dataclass(frozen=True)
class Resumen:
    media: float
    ic95_inferior: float
    ic95_superior: float
    posiciones: int
    ejecuciones: int


def resumir(muestras, repeticiones):
    por_posicion = defaultdict(list)
    for identificador, valor in muestras:
        por_posicion[identificador].append(valor)
    medias = [fmean(valores) for valores in por_posicion.values()]
    cantidad = len(medias)
    generador = Random(4004)
    replicas = sorted(
        fmean(generador.choices(medias, k=cantidad)) for _ in range(repeticiones)
    )
    return Resumen(
        fmean(medias), replicas[int(0.025 * (repeticiones - 1))],
        replicas[int(0.975 * (repeticiones - 1))], cantidad, len(muestras)
    )


def leer_corrida(ruta, permitir_parcial):
    with ruta.open(encoding="utf-8", newline="") as archivo:
        filas = list(csv.DictReader(archivo))
    if not filas or len({fila["corrida"] for fila in filas}) != 1:
        raise ValueError("El CSV debe contener una sola corrida con resultados.")
    if len(filas) != int(filas[0]["filas_esperadas"]) and not permitir_parcial:
        raise ValueError("Corrida incompleta. Reanúdala o usa --permitir-parcial para revisarla.")
    por_par = defaultdict(dict)
    for fila in filas:
        grupo = por_par[fila["id"], fila["semilla"]]
        if fila["enfoque"] in grupo:
            raise ValueError("Hay filas duplicadas para la misma posición, semilla y enfoque.")
        grupo[fila["enfoque"]] = fila
    pares = [grupo for grupo in por_par.values() if set(grupo) == set(ENFOQUES)]
    if not pares or (len(pares) != len(por_par) and not permitir_parcial):
        raise ValueError("Faltan comparaciones completas entre los tres enfoques.")
    return pares, filas[0]["tipo"] == "piloto", len(filas) != int(filas[0]["filas_esperadas"])


def calcular(pares, repeticiones):
    resumenes = {}
    niveles = list(dict.fromkeys(par["clasico"]["nivel"] for par in pares))
    for nivel in [None, *niveles]:
        muestras = defaultdict(list)
        for par in pares:
            clasico = par["clasico"]
            hibrido = par["hibrido"]
            if nivel is not None and clasico["nivel"] != nivel:
                continue
            identificador = clasico["id"]
            for enfoque, fila in par.items():
                acierto = identificador, 100 * int(fila["optima"])
                muestras[enfoque, "optimalidad_pct"].append(acierto)
                if fila["ganadora"] == "1":
                    muestras[enfoque, "optimalidad_en_ganadoras_pct"].append(acierto)
                for campo in ("nodos", "segundos_busqueda", "segundos_consulta", "segundos_total"):
                    if fila[campo] != "":
                        muestras[enfoque, campo].append((identificador, float(fila[campo])))
                for categoria in INCIDENCIAS:
                    valor = 100 * (fila["incidencia"] == categoria)
                    muestras[enfoque, categoria].append((identificador, valor))
                if enfoque == "hibrido":
                    muestras[enfoque, "respaldo_pct"].append(
                        (identificador, 100 * int(fila["respaldo"]))
                    )

            nodos_fijos = int(clasico["nodos"])
            ahorro = nodos_fijos - int(hibrido["nodos"])
            muestras["ablacion", "nodos_ahorrados_pct"].append(
                (identificador, 100 * ahorro / nodos_fijos)
            )
            # En la ablación solo se cambia el orden en la raíz; el clásico
            # es la misma búsqueda con el orden fijo.
            if hibrido["segundos_total"] != "":
                diferencia = float(hibrido["segundos_total"]) - float(clasico["segundos_total"])
                muestras["ablacion", "segundos_extra_hibrido"].append((identificador, diferencia))
                muestras["ablacion", "hibrido_mas_rapido_pct"].append(
                    (identificador, 100 * (diferencia < 0))
                )
        for (enfoque, metrica), valores in muestras.items():
            resumenes[nivel, enfoque, metrica] = resumir(valores, repeticiones)
    return niveles, resumenes


def generar_figuras(directorio, niveles, resumenes, etiqueta):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    directorio.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({
        "font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
        "axes.titleweight": "bold", "figure.facecolor": "white",
    })

    def guardar(figura, eje, nombre, titulo):
        eje.set_axisbelow(True)
        eje.grid(axis="y", color="#dfE5ea")
        eje.set_title(titulo + etiqueta, loc="left", pad=14)
        figura.tight_layout()
        figura.savefig(directorio / nombre, dpi=180, bbox_inches="tight")
        plt.close(figura)

    def por_nivel(nombre, titulo, unidad, metrica, enfoques, cero=False):
        figura, eje = plt.subplots(figsize=(8, 4.5))
        hay_datos = False
        for indice, enfoque in enumerate(enfoques):
            puntos = [
                (posicion + (indice - (len(enfoques) - 1) / 2) * 0.2, resumen)
                for posicion, nivel in enumerate(niveles)
                if (resumen := resumenes.get((nivel, enfoque, metrica))) is not None
            ]
            if puntos:
                hay_datos = True
                posiciones, valores = zip(*puntos)
                color = COLORES.get(enfoque, COLORES["hibrido"])
                eje.vlines(posiciones, [r.ic95_inferior for r in valores],
                           [r.ic95_superior for r in valores], color=color)
                eje.plot(posiciones, [r.media for r in valores], "o-",
                         color=color, label=NOMBRES.get(enfoque, "Híbrido frente a clásico"))
        if cero:
            eje.axhline(0, color="#52616a", linewidth=0.8)
        if not hay_datos:
            eje.text(0.5, 0.5, "Sin mediciones disponibles", ha="center", transform=eje.transAxes)
        elif len(enfoques) > 1:
            eje.legend(frameon=False)
        eje.set_xticks(range(len(niveles)), niveles)
        eje.set_xlabel("Nivel de dificultad")
        eje.set_ylabel(unidad)
        if hay_datos and metrica == "segundos_total":
            eje.set_yscale("log")
        guardar(figura, eje, nombre, titulo)

    por_nivel("01_optimalidad.png", "Jugadas óptimas por nivel", "Jugadas óptimas (%)",
              "optimalidad_pct", ENFOQUES)
    por_nivel("02_escalamiento_nodos.png", "Nodos explorados por nivel", "Nodos visitados",
              "nodos", ("clasico", "hibrido"))
    por_nivel("03_tiempo_total.png", "Tiempo de consulta y búsqueda por nivel", "Tiempo (s, escala logarítmica)",
              "segundos_total", ENFOQUES)
    por_nivel("04_ablacion.png", "Efecto del orden del LLM en la raíz", "Nodos ahorrados (%)",
              "nodos_ahorrados_pct", ("ablacion",), cero=True)

    figura, eje = plt.subplots(figsize=(9, 5))
    for indice, enfoque in enumerate(ENFOQUES):
        valores = [resumenes[None, enfoque, categoria] for categoria in INCIDENCIAS]
        posiciones = [fila + (indice - 1) * 0.19 for fila in range(len(valores))]
        eje.vlines(posiciones, [r.ic95_inferior for r in valores],
                   [r.ic95_superior for r in valores], color=COLORES[enfoque])
        eje.plot(posiciones, [r.media for r in valores], "o",
                 color=COLORES[enfoque], label=NOMBRES[enfoque])
    eje.set_xticks(range(len(INCIDENCIAS)), INCIDENCIAS.values(), rotation=24, ha="right")
    eje.set_ylabel("Ejecuciones con la incidencia (%)")
    eje.legend(frameon=False)
    guardar(figura, eje, "05_incidencias.png", "Incidencias por enfoque")


def principal():
    argumentos = ArgumentParser(description=__doc__)
    argumentos.add_argument("corridas", type=Path)
    argumentos.add_argument("--tablas", type=Path, default=Path("results"))
    argumentos.add_argument("--figuras", type=Path, default=Path("fig"))
    argumentos.add_argument("--permitir-parcial", action="store_true")
    argumentos.add_argument("--remuestreos", type=int, default=2000)
    opciones = argumentos.parse_args()
    if opciones.remuestreos < 100:
        argumentos.error("Indica al menos 100 remuestreos.")
    try:
        pares, piloto, parcial = leer_corrida(opciones.corridas, opciones.permitir_parcial)
        niveles, resumenes = calcular(pares, opciones.remuestreos)
        filas = [
            {
                "alcance": "global" if nivel is None else "nivel", "nivel": nivel,
                "enfoque": enfoque, "metrica": metrica, **asdict(resumen),
            }
            for (nivel, enfoque, metrica), resumen in resumenes.items()
        ]
        guardar_csv(opciones.tablas / "resumen.csv", filas, list(filas[0]))
        etiqueta = " · Piloto" if piloto else ""
        if parcial:
            etiqueta += " · Corrida parcial"
        generar_figuras(opciones.figuras, niveles, resumenes, etiqueta)
    except (ValueError, OSError, KeyError, ImportError) as error:
        argumentos.exit(1, f"{error}\n")
    print(f"{len(pares)} comparaciones emparejadas. Tablas en {opciones.tablas} y figuras en {opciones.figuras}.")


if __name__ == "__main__":
    principal()
