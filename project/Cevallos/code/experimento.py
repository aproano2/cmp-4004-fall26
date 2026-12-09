"""Ejecuta los tres enfoques de Nim sobre un archivo de posiciones."""

from argparse import ArgumentParser
import csv
from dataclasses import dataclass
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
from random import Random
import sys
from tempfile import NamedTemporaryFile
from time import perf_counter

from consulta_llm import ConfiguracionLLM, DIRECTORIO_CACHE
from enfoques_llm import hibrido, llm_puro
from minimax import minimax
from nim import Estado
from verificador import referencia

LIMITE_TOKENS = 256
ENFOQUES = ("clasico", "llm_puro", "hibrido")


@dataclass(frozen=True)
class Posicion:
    identificador: str
    nivel: str
    estado: Estado


def leer_posiciones(ruta: Path) -> list[Posicion]:
    posiciones = []
    identificadores = set()
    estados = set()
    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        lector = csv.DictReader(archivo)
        campos = {"id", "nivel", "pila_0", "pila_1", "pila_2"}
        if not campos.issubset(lector.fieldnames or []):
            raise ValueError("El CSV necesita las columnas id,nivel,pila_0,pila_1,pila_2.")
        for fila in lector:
            try:
                identificador = fila["id"].strip()
                nivel = fila["nivel"].strip()
                estado = tuple(int(fila[f"pila_{indice}"]) for indice in range(3))
            except (AttributeError, TypeError, ValueError) as error:
                raise ValueError(f"Campos inválidos en la línea {lector.line_num}.") from error
            if not identificador or not nivel or identificador in identificadores:
                raise ValueError(f"ID vacío o repetido, o nivel vacío, en línea {lector.line_num}.")
            if min(estado) < 0 or not sum(estado) or estado in estados:
                raise ValueError(f"Posición negativa, terminal o repetida en línea {lector.line_num}.")
            identificadores.add(identificador)
            estados.add(estado)
            posiciones.append(Posicion(identificador, nivel, estado))
    if not posiciones:
        raise ValueError("El CSV debe contener al menos una posición.")
    return posiciones


def guardar_csv(ruta: Path, filas: list[dict], campos: list[str]) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="", dir=ruta.parent, delete=False
    ) as archivo:
        temporal = Path(archivo.name)
        try:
            escritor = csv.DictWriter(archivo, fieldnames=campos)
            escritor.writeheader()
            escritor.writerows(filas)
            archivo.close()
            temporal.replace(ruta)
        finally:
            temporal.unlink(missing_ok=True)


def medir(enfoque, posicion, configuracion, cache, gana, optimas):
    estado = posicion.estado
    consulta = None
    respuesta = "no_aplica"
    if enfoque == "clasico":
        inicio = perf_counter()
        busqueda = minimax(estado)
        segundos_busqueda = perf_counter() - inicio
        jugada = busqueda.jugada
    else:
        ejecutar = llm_puro if enfoque == "llm_puro" else hibrido
        resultado = ejecutar(estado, configuracion, cache)
        busqueda = resultado.busqueda
        jugada = resultado.jugada
        consulta = resultado.consulta
        segundos_busqueda = resultado.segundos_busqueda
        respuesta = resultado.estado_respuesta

    optima = jugada in optimas
    respaldo = enfoque == "hibrido" and respuesta != "valida"
    incidencia = "sin_incidencia"
    if respuesta not in ("no_aplica", "valida"):
        incidencia = respuesta
    elif not optima:
        incidencia = "jugada_suboptima"
    elif busqueda is not None and busqueda.valor != (1 if gana else -1):
        incidencia = "valor_incorrecto"

    segundos_consulta = consulta.segundos_originales if consulta else None
    segundos_total = segundos_busqueda if enfoque == "clasico" else None
    if segundos_consulta is not None:
        segundos_total = segundos_consulta + (segundos_busqueda or 0)
    return {
        "enfoque": enfoque,
        "jugada": json.dumps(jugada),
        "optima": int(optima),
        "valor_busqueda": busqueda.valor if busqueda else None,
        "nodos": busqueda.nodos if busqueda else None,
        "segundos_busqueda": segundos_busqueda,
        "segundos_consulta": segundos_consulta,
        "segundos_total": segundos_total,
        "desde_cache": int(consulta.desde_cache) if consulta else None,
        "estado_respuesta": respuesta,
        "respaldo": int(respaldo),
        "incidencia": incidencia,
        "respuesta_original": consulta.respuesta if consulta else None,
        "error_consulta": consulta.error if consulta else None,
    }


def ejecutar_experimento(opciones):
    posiciones = leer_posiciones(opciones.posiciones)
    niveles = {posicion.nivel for posicion in posiciones}
    if len(set(opciones.semillas)) != len(opciones.semillas):
        raise ValueError("Las semillas deben ser distintas.")
    if not isfinite(opciones.temperatura) or opciones.temperatura < 0:
        raise ValueError("La temperatura debe ser finita y no negativa.")
    if not opciones.piloto:
        if len(posiciones) < 100 or len(niveles) < 4:
            raise ValueError("Se requieren 100 posiciones y 4 niveles. Para probar usa --piloto.")
        if opciones.temperatura > 0 and len(opciones.semillas) < 3:
            raise ValueError("Usa al menos tres semillas con temperatura positiva.")

    huella = sha256()
    huella.update(opciones.posiciones.read_bytes())
    huella.update(repr((
        opciones.piloto, opciones.proveedor, opciones.modelo, opciones.temperatura,
        opciones.semillas, opciones.cache.resolve(),
    )).encode())
    for nombre in (
        "experimento.py", "consulta_llm.py", "enfoques_llm.py",
        "nim.py", "minimax.py", "verificador.py",
    ):
        huella.update(Path(__file__).with_name(nombre).read_bytes())
    corrida = huella.hexdigest()
    total = len(posiciones) * len(opciones.semillas) * len(ENFOQUES)
    claves = {
        (posicion.identificador, str(semilla), enfoque)
        for posicion in posiciones for semilla in opciones.semillas for enfoque in ENFOQUES
    }
    filas = []
    registradas = set()
    if opciones.salida.exists():
        with opciones.salida.open(encoding="utf-8", newline="") as archivo:
            filas = list(csv.DictReader(archivo))
        if not filas:
            raise ValueError("El CSV de salida existe y no contiene una corrida.")
        for fila in filas:
            clave = fila["id"], fila["semilla"], fila["enfoque"]
            if fila["corrida"] != corrida or clave not in claves or clave in registradas:
                raise ValueError("El archivo de salida no coincide con esta corrida. Usa otra ruta.")
            registradas.add(clave)

    referencias = {}
    if opciones.referencias:
        if opciones.referencias.resolve() in (opciones.posiciones.resolve(), opciones.salida.resolve()):
            raise ValueError("Usa rutas distintas para posiciones, referencias y resultados.")
        filas_referencia = []
        for posicion in posiciones:
            gana, optimas = referencia(posicion.estado)
            referencias[posicion.identificador] = gana, optimas
            filas_referencia.append({
                "id": posicion.identificador, "ganadora": int(gana),
                "jugadas_optimas": json.dumps(optimas),
            })
        guardar_csv(opciones.referencias, filas_referencia, list(filas_referencia[0]))

    for posicion in posiciones:
        pendientes = [
            semilla for semilla in opciones.semillas
            if any((posicion.identificador, str(semilla), enfoque) not in registradas
                   for enfoque in ENFOQUES)
        ]
        if not pendientes:
            continue
        if posicion.identificador in referencias:
            gana, optimas = referencias[posicion.identificador]
        else:
            gana, optimas = referencia(posicion.estado)
        for semilla in pendientes:
            configuracion = ConfiguracionLLM(
                opciones.proveedor, opciones.modelo, opciones.temperatura, semilla,
                LIMITE_TOKENS if opciones.proveedor == "ollama" else None,
            )
            enfoques = list(ENFOQUES)
            Random(f"{semilla}:{posicion.identificador}").shuffle(enfoques)
            for enfoque in enfoques:
                if (posicion.identificador, str(semilla), enfoque) in registradas:
                    continue
                fila = {
                    "corrida": corrida, "filas_esperadas": total,
                    "tipo": "piloto" if opciones.piloto else "experimento",
                    "id": posicion.identificador, "nivel": posicion.nivel,
                    "pila_0": posicion.estado[0], "pila_1": posicion.estado[1],
                    "pila_2": posicion.estado[2], "fichas": sum(posicion.estado),
                    "ganadora": int(gana), "jugadas_optimas": json.dumps(optimas),
                    "proveedor": opciones.proveedor, "modelo": opciones.modelo,
                    "temperatura": opciones.temperatura, "semilla": semilla,
                    "limite_tokens": configuracion.limite_tokens,
                    **medir(enfoque, posicion, configuracion, opciones.cache, gana, optimas),
                }
                nuevas = filas + [fila]
                guardar_csv(opciones.salida, nuevas, list(fila))
                filas = nuevas
                print(f"{len(filas)}/{total} · {posicion.identificador} · {enfoque}", file=sys.stderr)
                if fila["estado_respuesta"] == "error_consulta" and opciones.detener_por_error:
                    raise ValueError(
                        f"Consulta fallida, registrada en {opciones.salida}. {fila['error_consulta']}"
                    )
    print(f"{len(filas)} filas guardadas en {opciones.salida}.")


def principal():
    argumentos = ArgumentParser(description=__doc__)
    argumentos.add_argument("posiciones", type=Path)
    argumentos.add_argument("--salida", type=Path, default=Path("results/corridas.csv"))
    argumentos.add_argument("--referencias", type=Path)
    argumentos.add_argument("--cache", type=Path, default=DIRECTORIO_CACHE)
    argumentos.add_argument("--proveedor", choices=("ollama", "manual"), default="ollama")
    argumentos.add_argument("--modelo", default="qwen2.5:3b")
    argumentos.add_argument("--temperatura", type=float, default=0.2)
    argumentos.add_argument("--semillas", type=int, nargs="+", default=[0, 1, 2])
    argumentos.add_argument("--piloto", action="store_true")
    argumentos.add_argument("--detener-por-error", action="store_true")
    opciones = argumentos.parse_args()
    try:
        ejecutar_experimento(opciones)
    except (ValueError, OSError, KeyError) as error:
        argumentos.exit(1, f"{error}\n")


if __name__ == "__main__":
    principal()
