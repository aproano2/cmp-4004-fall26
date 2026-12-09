"""LLM puro e híbrido para Nim, con un comando para comparar una posición."""

from argparse import ArgumentParser
from dataclasses import dataclass, asdict
import json
from pathlib import Path
from time import perf_counter
from typing import Optional

from consulta_llm import ConfiguracionLLM, Consulta, DIRECTORIO_CACHE, consultar
from minimax import ResultadoBusqueda, minimax
from nim import Estado, Jugada, jugadas_legales
from verificador import jugada_optima


@dataclass(frozen=True)
class ResultadoLLM:
    jugada: Optional[Jugada]
    estado_respuesta: str
    consulta: Optional[Consulta]
    busqueda: Optional[ResultadoBusqueda]
    segundos_busqueda: Optional[float]


def _leer_jugada(datos: object) -> Optional[Jugada]:
    if isinstance(datos, list) and len(datos) == 2:
        pila, cantidad = datos
        if type(pila) is int and type(cantidad) is int:
            return pila, cantidad
    return None


def _ejecutar(
    estado: Estado,
    hibrido: bool,
    configuracion: ConfiguracionLLM,
    directorio: Path,
) -> ResultadoLLM:
    legales = jugadas_legales(estado)
    seleccion = None
    orden = None
    consulta = None
    estado_respuesta = "juego_terminado"
    if legales:
        tarea = (
            'Ordena TODAS las jugadas legales de mejor a peor, cada una exactamente una vez. '
            'Devuelve solo un objeto JSON con la clave "orden" y una lista de pares.'
            if hibrido else
            'Elige la mejor jugada legal. Devuelve solo un objeto JSON con la clave '
            '"jugada" y un par [pila, cantidad].'
        )
        instruccion = (
            "Nim tiene tres pilas. En cada turno se retiran de una a tres fichas "
            "de una sola pila. Gana quien retira la última ficha. Los índices "
            "empiezan en cero y las pilas mantienen su posición.\n"
            f"Estado: {json.dumps(estado)}\n"
            f"Jugadas legales: {json.dumps(legales)}\n{tarea}"
        )
        consulta = consultar(instruccion, configuracion, directorio)
        estado_respuesta = "error_consulta"
        if consulta.respuesta is not None:
            estado_respuesta = "formato_invalido"
            try:
                datos = json.loads(consulta.respuesta)
            except ValueError:
                datos = None
            if isinstance(datos, dict):
                if hibrido and isinstance(datos.get("orden"), list):
                    propuestas = [_leer_jugada(par) for par in datos["orden"]]
                    if len(propuestas) == len(legales) and set(propuestas) == set(legales):
                        orden = propuestas
                        estado_respuesta = "valida"
                    else:
                        estado_respuesta = "orden_invalido"
                elif not hibrido and "jugada" in datos:
                    seleccion = _leer_jugada(datos["jugada"])
                    if seleccion in legales:
                        estado_respuesta = "valida"
                    elif seleccion is not None:
                        seleccion = None
                        estado_respuesta = "jugada_ilegal"

    if not hibrido:
        return ResultadoLLM(seleccion, estado_respuesta, consulta, None, None)
    inicio = perf_counter()
    busqueda = minimax(estado, orden)
    segundos = perf_counter() - inicio
    return ResultadoLLM(busqueda.jugada, estado_respuesta, consulta, busqueda, segundos)


def llm_puro(
    estado: Estado,
    configuracion: ConfiguracionLLM = ConfiguracionLLM(),
    directorio: Path = DIRECTORIO_CACHE,
) -> ResultadoLLM:
    """Devuelve la propuesta del LLM si es legal, sin corregirla."""
    return _ejecutar(estado, False, configuracion, directorio)


def hibrido(
    estado: Estado,
    configuracion: ConfiguracionLLM = ConfiguracionLLM(),
    directorio: Path = DIRECTORIO_CACHE,
) -> ResultadoLLM:
    """Usa el orden del LLM en la raíz o el orden fijo si la respuesta falla."""
    return _ejecutar(estado, True, configuracion, directorio)


def principal() -> None:
    argumentos = ArgumentParser(description=__doc__)
    argumentos.add_argument("pilas", nargs=3, type=int)
    argumentos.add_argument("--proveedor", choices=("ollama", "manual"), default="ollama")
    argumentos.add_argument("--modelo", default="qwen2.5:3b")
    argumentos.add_argument("--temperatura", type=float, default=0.0)
    argumentos.add_argument("--semilla", type=int, default=0)
    argumentos.add_argument("--cache", type=Path, default=DIRECTORIO_CACHE)
    opciones = argumentos.parse_args()
    if any(fichas < 0 for fichas in opciones.pilas):
        argumentos.error("Cada pila debe contener un número no negativo de fichas.")

    estado = tuple(opciones.pilas)
    configuracion = ConfiguracionLLM(
        opciones.proveedor, opciones.modelo, opciones.temperatura, opciones.semilla
    )
    inicio = perf_counter()
    clasico = minimax(estado)
    segundos_clasico = perf_counter() - inicio
    puro = llm_puro(estado, configuracion, opciones.cache)
    combinado = hibrido(estado, configuracion, opciones.cache)
    segundos_consulta = (
        combinado.consulta.segundos_originales if combinado.consulta else None
    )
    segundos_hibrido_con_consulta = (
        segundos_consulta + combinado.segundos_busqueda
        if segundos_consulta is not None else None
    )
    salida = {
        "estado": estado,
        "comparacion": {
            "nodos_ahorrados": clasico.nodos - combinado.busqueda.nodos,
            "segundos_hibrido_consulta_mas_busqueda": segundos_hibrido_con_consulta,
        },
        "clasico": {
            **clasico._asdict(),
            "segundos_busqueda": segundos_clasico,
            "optima": jugada_optima(estado, clasico.jugada),
        },
        "llm_puro": {**asdict(puro), "optima": jugada_optima(estado, puro.jugada)},
        "hibrido": {
            **asdict(combinado),
            "busqueda": combinado.busqueda._asdict(),
            "optima": jugada_optima(estado, combinado.jugada),
        },
    }
    print(json.dumps(salida, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    principal()
