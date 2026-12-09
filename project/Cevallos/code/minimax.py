"""Minimax con poda alfa-beta y orden fijo para Nim."""

from typing import NamedTuple, Optional

from nim import Estado, Jugada, aplicar_jugada, juego_terminado, jugadas_legales


class ResultadoBusqueda(NamedTuple):
    jugada: Optional[Jugada]
    valor: int
    nodos: int


def minimax(
    estado: Estado, orden_raiz: Optional[list[Jugada]] = None
) -> ResultadoBusqueda:
    """Elige una jugada óptima y cuenta las visitas, incluida la raíz.

    El valor es +1 si gana el jugador al turno y -1 si pierde, suponiendo
    juego óptimo. Se conserva la primera jugada en caso de empate.
    """
    jugadas_raiz = jugadas_legales(estado)
    if orden_raiz is not None:
        if sorted(orden_raiz) != jugadas_raiz:
            raise ValueError("El orden debe incluir cada jugada legal exactamente una vez.")
        jugadas_raiz = orden_raiz

    nodos = 1
    if juego_terminado(estado):
        return ResultadoBusqueda(None, -1, nodos)

    def evaluar(posicion: Estado, alfa: int, beta: int) -> int:
        # Negamax: lo que gana un jugador lo pierde el otro.
        nonlocal nodos
        nodos += 1
        if juego_terminado(posicion):
            return -1

        mejor_valor = -2
        for jugada in jugadas_legales(posicion):
            siguiente = aplicar_jugada(posicion, jugada)
            valor = -evaluar(siguiente, -beta, -alfa)
            mejor_valor = max(mejor_valor, valor)
            alfa = max(alfa, mejor_valor)
            if alfa >= beta:
                break
        return mejor_valor

    mejor_jugada = None
    mejor_valor = -2
    for jugada in jugadas_raiz:
        siguiente = aplicar_jugada(estado, jugada)
        valor = -evaluar(siguiente, -2, -mejor_valor)
        if valor > mejor_valor:
            mejor_jugada = jugada
            mejor_valor = valor
    return ResultadoBusqueda(mejor_jugada, mejor_valor, nodos)
