import numpy as np
from swarm import SEED


def random_search(budget, dim, bounds=(-5.12, 5.12), rng=None):
    if rng is None:
        rng = np.random.default_rng(SEED)
    low, high = bounds

    while not budget.exhausted():
        x = rng.uniform(low, high, size=dim)
        budget(x)


def hill_climbing(budget, dim, bounds=(-5.12, 5.12), rng=None, step=0.05, patience=30):
    if rng is None:
        rng = np.random.default_rng(SEED)
    low, high = bounds
    sigma = step * (high - low)  # ajustamos el tamaño de paso al rango

    while not budget.exhausted():
        actual = rng.uniform(low, high, size=dim)
        val_actual = budget(actual)
        sin_mejora = 0

        # random restart si lleva muchos intentos sin mejorar
        while sin_mejora < patience and not budget.exhausted():
            vecino = actual.copy()
            idx = rng.integers(dim)
            vecino[idx] = np.clip(actual[idx] + rng.normal(0, sigma), low, high)
            
            val_vecino = budget(vecino)
            if val_vecino < val_actual:
                actual = vecino
                val_actual = val_vecino
                sin_mejora = 0
            else:
                sin_mejora += 1