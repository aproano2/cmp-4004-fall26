"""Verifica posiciones y jugadas de Nim con programación dinámica."""

from itertools import product
from typing import Optional

from nim import Estado, Jugada


def _sucesores(estado: Estado):
    """Enumera las transiciones directamente a partir de las reglas."""
    for indice, fichas in enumerate(estado):
        for retiro in range(1, min(fichas, 3) + 1):
            siguiente = estado[:indice] + (fichas - retiro,) + estado[indice + 1:]
            yield (indice, retiro), siguiente


def _tabla_resultados(limite: Estado) -> dict[Estado, bool]:
    resultados: dict[Estado, bool] = {}
    # Cada sucesor es menor en orden lexicográfico y ya está en la tabla.
    for estado in product(*(range(fichas + 1) for fichas in limite)):
        resultados[estado] = any(
            not resultados[siguiente] for _, siguiente in _sucesores(estado)
        )
    return resultados


def posicion_ganadora(estado: Estado) -> bool:
    """Indica si el jugador al turno puede forzar la victoria."""
    return _tabla_resultados(estado)[estado]


def jugada_optima(estado: Estado, jugada: Optional[Jugada]) -> bool:
    """Comprueba si una jugada legal alcanza el mejor resultado posible.

    En una posición perdedora, toda jugada legal es óptima. En el estado
    terminal, solo se acepta None para representar la ausencia de jugada.
    """
    if estado == (0, 0, 0):
        return jugada is None
    if jugada is None:
        return False
    indice, retiro = jugada
    if type(indice) is not int or type(retiro) is not int:
        return False

    for candidata, siguiente in _sucesores(estado):
        if candidata == jugada:
            resultados = _tabla_resultados(estado)
            return resultados[estado] == (not resultados[siguiente])
    return False


def referencia(estado: Estado) -> tuple[bool, list[Jugada]]:
    """Devuelve si la posición es ganadora y todas sus jugadas óptimas."""
    resultados = _tabla_resultados(estado)
    gana = resultados[estado]
    optimas = [
        jugada for jugada, siguiente in _sucesores(estado)
        if gana == (not resultados[siguiente])
    ]
    return gana, optimas
