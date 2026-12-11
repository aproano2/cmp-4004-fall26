"""Utilidades internas; cada evaluación pasa por el Budget suministrado."""
import numpy as np
try:
    from budget import BudgetExhausted
except ModuleNotFoundError as exc:
    if exc.name != 'budget':
        raise
    from _soporte_local import BudgetExhausted


class Mejor:
    def __init__(self, budget):
        self.budget = budget
        self.x = None
        self.valor = float('inf')

    def evaluar(self, x):
        valor = self.budget(x)
        if self.x is None or valor < self.valor:
            self.x = x.copy()
            self.valor = valor
        return valor


def parametros(defaults, params):
    desconocidos = set(params) - set(defaults)
    if desconocidos:
        raise ValueError(f'Parámetros desconocidos: {sorted(desconocidos)}')
    return dict(defaults, **params)


def entero(valor, nombre, minimo=1):
    if not isinstance(valor, (int, np.integer)) or valor < minimo:
        raise ValueError(f'{nombre} debe ser entero >= {minimo}')


def probabilidad(valor, nombre):
    if not np.isfinite(valor) or not 0 <= valor <= 1:
        raise ValueError(f'{nombre} debe estar entre 0 y 1')


def verificar(problema, tipos):
    if problema.tipo not in tipos:
        raise NotImplementedError(f'Tipo no soportado: {problema.tipo}')
    entero(problema.tamano, 'tamano')


def inversion(x, rng):
    y = list(x)
    if len(y) > 1:
        a, b = sorted(rng.choice(len(y), 2, replace=False))
        y[a:b+1] = reversed(y[a:b+1])
    return y
