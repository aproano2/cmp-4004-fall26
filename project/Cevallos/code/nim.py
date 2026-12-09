"""Reglas de Nim con tres pilas y retiros de una a tres fichas."""

Estado = tuple[int, int, int]
Jugada = tuple[int, int]


def jugadas_legales(estado: Estado) -> list[Jugada]:
    """Devuelve las jugadas por índice de pila y cantidad ascendente."""
    return [
        (pila, cantidad)
        for pila, fichas in enumerate(estado)
        for cantidad in range(1, min(3, fichas) + 1)
    ]


def aplicar_jugada(estado: Estado, jugada: Jugada) -> Estado:
    """Devuelve un nuevo estado o lanza ValueError si la jugada es inválida."""
    pila, cantidad = jugada
    if type(pila) is not int or not 0 <= pila < len(estado):
        raise ValueError("El índice de pila debe ser 0, 1 o 2.")
    if type(cantidad) is not int or not 1 <= cantidad <= 3:
        raise ValueError("La cantidad debe ser un entero entre 1 y 3.")
    if cantidad > estado[pila]:
        raise ValueError("La pila no tiene suficientes fichas.")

    pilas = list(estado)
    pilas[pila] -= cantidad
    return tuple(pilas)


def juego_terminado(estado: Estado) -> bool:
    """Indica si todas las pilas están vacías."""
    return estado == (0, 0, 0)
