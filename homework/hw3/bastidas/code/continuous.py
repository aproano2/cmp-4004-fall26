"""Algoritmos para problemas continuos. Todos reciben un `Budget` y gastan
evaluaciones SOLO a través de él; terminan cuando el presupuesto se acaba.

Origen de cada algoritmo (lo que se pide declarar):
  * ga_real ............ DESDE CERO (nuestro). GA de codificación real.
  * sa_continuous ...... DESDE CERO (nuestro). Recocido simulado con paso adaptativo.
  * random_search ...... línea base obligatoria (trivial).
  * hill_climb_restarts  línea base obligatoria "hill climbing con reinicios" (nuestro).
  * pso ................ ADAPTADO de studios/week-11/swarm.py (se agregaron cotas
                         genéricas y el manejo de presupuesto parcial; la lógica es igual).
  * abc ................ ADAPTADO de studios/week-11/swarm.py (igual que arriba).
"""
import numpy as np

from problems import BudgetExhausted


# =============================================================================
# Líneas base
# =============================================================================

def random_search(budget, dim, bounds, rng):
    """Muestrea puntos uniformes en la caja hasta gastar el presupuesto."""
    lo, hi = bounds
    best_x, best_f = None, np.inf
    try:
        while True:
            x = rng.uniform(lo, hi, dim)
            f = budget(x)
            if f < best_f:
                best_x, best_f = x, f
    except BudgetExhausted:
        pass
    return best_x


def hill_climb_restarts(budget, dim, bounds, rng, step0=0.1, patience=None,
                        min_step=1e-8):
    """Hill climbing estocástico (primer mejor) con reinicios aleatorios.

    Desde un punto al azar propone x + N(0, σ²) y acepta solo si mejora.
    σ empieza en step0·(rango) y se reduce a la mitad tras `patience` fallos
    seguidos; cuando σ < min_step·rango el punto es un óptimo local a efectos
    prácticos y se REINICIA en otro punto al azar.
    """
    lo, hi = bounds
    span = hi - lo
    patience = patience or 10 * dim
    best_x = None
    try:
        while True:                                   # un reinicio por vuelta
            x = rng.uniform(lo, hi, dim)
            fx = budget(x)
            sigma, fails = step0 * span, 0
            while sigma > min_step * span:
                cand = np.clip(x + rng.normal(0, sigma, dim), lo, hi)
                fc = budget(cand)
                if fc < fx:
                    x, fx, fails = cand, fc, 0
                else:
                    fails += 1
                    if fails >= patience:
                        sigma *= 0.5
                        fails = 0
            best_x = x
    except BudgetExhausted:
        pass
    return best_x


# =============================================================================
# Algoritmo genético de codificación real — DESDE CERO
# =============================================================================

def ga_real(budget, dim, bounds, rng, pop_size=100, pc=0.9, sigma=0.1,
            pm=None, tournament=3, elite=2, blx_alpha=0.5):
    """GA generacional de codificación real.

    - selección por torneo de tamaño `tournament`
    - cruce BLX-α con probabilidad pc (el hijo se muestrea en el intervalo de los
      padres ampliado α a cada lado)
    - mutación gaussiana gen a gen con prob. pm (por defecto 1/d) y desviación
      sigma·(rango)
    - elitismo: los `elite` mejores pasan sin cambios
    Cada hijo cuesta una evaluación; la población inicial cuesta pop_size.
    """
    lo, hi = bounds
    span = hi - lo
    pm = pm if pm is not None else 1.0 / dim
    P = rng.uniform(lo, hi, (pop_size, dim))
    fit = np.empty(pop_size)
    try:
        for i in range(pop_size):
            fit[i] = budget(P[i])
    except BudgetExhausted:
        return P[int(np.argmin(fit[:max(i, 1)]))]

    def pick():
        idx = rng.integers(pop_size, size=tournament)
        return P[idx[np.argmin(fit[idx])]]

    try:
        while True:
            order = np.argsort(fit)
            newP = [P[k].copy() for k in order[:elite]]
            newF = [fit[k] for k in order[:elite]]
            while len(newP) < pop_size:
                a, b = pick(), pick()
                if rng.random() < pc:                       # BLX-α
                    cmin, cmax = np.minimum(a, b), np.maximum(a, b)
                    ext = blx_alpha * (cmax - cmin)
                    child = rng.uniform(cmin - ext, cmax + ext)
                else:
                    child = a.copy()
                mask = rng.random(dim) < pm                 # mutación gaussiana
                child[mask] += rng.normal(0, sigma * span, mask.sum())
                child = np.clip(child, lo, hi)
                newF.append(budget(child))
                newP.append(child)
            P, fit = np.array(newP), np.array(newF)
    except BudgetExhausted:
        # la generación incompleta se descarta; el mejor ya está en budget.best
        if newP:
            allP = np.vstack([P, np.array(newP)])
            allF = np.concatenate([fit, np.array(newF)])
            return allP[int(np.argmin(allF))]
    return P[int(np.argmin(fit))]


# =============================================================================
# Recocido simulado continuo — DESDE CERO
# =============================================================================

def sa_continuous(budget, dim, bounds, rng, T0=None, T_end_frac=1e-6,
                  step0=0.1, target_acc=0.3, adapt_every=None):
    """Recocido simulado con enfriamiento geométrico ajustado al presupuesto.

    - movimiento: x' = x + N(0, σ²) en UNA coordenada al azar si d > 2
      (así el paso no se diluye en dimensión alta) o en todas si d ≤ 2
    - aceptación de Metropolis: exp(−Δ/T)
    - T baja de T0 a T0·T_end_frac a lo largo de TODO el presupuesto, así que
      el programa de enfriamiento depende de las evaluaciones, no de iteraciones
    - σ se adapta para mantener la tasa de aceptación cerca de target_acc
    - T0 se calibra con 20·d evaluaciones iniciales (cuentan en el presupuesto)
    """
    lo, hi = bounds
    span = hi - lo
    adapt_every = adapt_every or 50
    x = rng.uniform(lo, hi, dim)
    try:
        fx = budget(x)
        best_x, best_f = x.copy(), fx
        if T0 is None:                     # calibración: |Δ| típico de un paso
            deltas = []
            for _ in range(min(20 * dim, budget.remaining() // 10)):
                y = x.copy()                       # mismo tipo de movimiento que abajo
                if dim > 2:
                    j = rng.integers(dim)
                    y[j] += rng.normal(0, step0 * span)
                else:
                    y += rng.normal(0, step0 * span, dim)
                y = np.clip(y, lo, hi)
                deltas.append(abs(budget(y) - fx))
            T0 = float(np.median(deltas)) + 1e-12
        n_left = max(1, budget.remaining())
        decay = T_end_frac ** (1.0 / n_left)
        T, sigma = T0, step0 * span
        acc = tries = 0
        while True:
            y = x.copy()
            if dim > 2:
                j = rng.integers(dim)
                y[j] += rng.normal(0, sigma)
            else:
                y += rng.normal(0, sigma, dim)
            y = np.clip(y, lo, hi)
            fy = budget(y)
            tries += 1
            if fy <= fx or rng.random() < np.exp(-(fy - fx) / T):
                x, fx = y, fy
                acc += 1
                if fx < best_f:
                    best_x, best_f = x.copy(), fx
            T *= decay
            if tries == adapt_every:       # regla de aceptación objetivo
                rate = acc / tries
                sigma *= 1.2 if rate > target_acc else 0.8
                sigma = float(np.clip(sigma, 1e-9 * span, span))
                acc = tries = 0
    except BudgetExhausted:
        pass
    return best_x


# =============================================================================
# PSO — adaptado de studios/week-11/swarm.py
# =============================================================================

def pso(budget, dim, bounds, rng, n=30, w=(0.9, 0.4), c1=1.5, c2=1.5, clamp=True):
    lo, hi = bounds
    x = rng.uniform(lo, hi, (n, dim))
    v = rng.uniform(-1, 1, (n, dim))
    v_max = 0.2 * (hi - lo)
    p_val = np.full(n, np.inf)
    try:
        for i in range(n):
            p_val[i] = budget(x[i])
    except BudgetExhausted:
        return x[int(np.argmin(p_val))]
    p_best = x.copy()
    g_best = p_best[p_val.argmin()].copy()
    g_val = p_val.min()
    total = max(1, budget.max_evals // n)
    t = 0
    while not budget.exhausted():
        frac = min(1.0, t / total)
        wt = w[0] + (w[1] - w[0]) * frac          # inercia decreciente lineal
        r1, r2 = rng.random((n, dim)), rng.random((n, dim))
        v = wt * v + c1 * r1 * (p_best - x) + c2 * r2 * (g_best - x)
        if clamp:
            v = np.clip(v, -v_max, v_max)
        x = np.clip(x + v, lo, hi)
        for i in range(n):                        # presupuesto parcial: partícula a partícula
            try:
                val = budget(x[i])
            except BudgetExhausted:
                return g_best
            if val < p_val[i]:
                p_val[i], p_best[i] = val, x[i].copy()
                if val < g_val:
                    g_val, g_best = val, x[i].copy()
        t += 1
    return g_best


# =============================================================================
# ABC — adaptado de studios/week-11/swarm.py
# =============================================================================

def abc(budget, dim, bounds, rng, n_sources=20, limit=None):
    """Colonia artificial de abejas (Karaboga 2007). `limit` por defecto es
    n_sources·d (la recomendación de Karaboga); el studio usaba 40 fijo, que en
    d = 30 provoca abandonos casi constantes."""
    lo, hi = bounds
    limit = limit or n_sources * dim
    X = rng.uniform(lo, hi, (n_sources, dim))
    fx = np.full(n_sources, np.inf)
    try:
        for i in range(n_sources):
            fx[i] = budget(X[i])
    except BudgetExhausted:
        return X[int(np.argmin(fx))]
    trials = np.zeros(n_sources, dtype=int)

    def fitness(f):
        return 1.0 / (1.0 + f) if f >= 0 else 1.0 + abs(f)

    def try_neighbour(i):
        k = int(rng.integers(n_sources - 1))
        k = k + 1 if k >= i else k                 # k ≠ i
        j = int(rng.integers(dim))
        cand = X[i].copy()
        cand[j] = np.clip(X[i, j] + rng.uniform(-1, 1) * (X[i, j] - X[k, j]), lo, hi)
        fc = budget(cand)
        if fc < fx[i]:
            X[i], fx[i], trials[i] = cand, fc, 0
        else:
            trials[i] += 1

    try:
        while True:
            for i in range(n_sources):                         # empleadas
                try_neighbour(i)
            fit = np.array([fitness(f) for f in fx])           # observadoras
            probs = fit / fit.sum()
            for _ in range(n_sources):
                try_neighbour(int(rng.choice(n_sources, p=probs)))
            worst = int(trials.argmax())                       # exploradora
            if trials[worst] > limit:
                X[worst] = rng.uniform(lo, hi, dim)
                trials[worst] = 0
                fx[worst] = budget(X[worst])
    except BudgetExhausted:
        pass
    return X[int(np.argmin(fx))]


ALGORITHMS = {
    "GA": ga_real,
    "SA": sa_continuous,
    "PSO": pso,
    "ABC": abc,
    "RS": random_search,
    "HC-restarts": hill_climb_restarts,
}
