"""Algoritmos para TSP. Una evaluación = puntuar UN tour completo vía Budget.

Origen:
  * ga_tsp ........ DESDE CERO (nuestro): OX + mutación por inversión, torneo, elitismo.
  * sa_tsp ........ DESDE CERO (nuestro): movimientos 2-opt, Metropolis, enfriamiento
                    geométrico ajustado al presupuesto.
  * abc_tsp ....... DESDE CERO (nuestro): versión discreta del ABC del studio, para
                    comparar hormigas contra abejas en el MISMO problema.
  * aco ........... ADAPTADO de studios/week-11/swarm.py: matriz de distancias
                    genérica y muestreo por ruleta vectorizado (misma regla P(i→j)).
  * random_tours .. línea base obligatoria.
  * nn_2opt ....... línea base obligatoria "vecino más cercano + 2-opt"; cada movimiento
                    2-opt que prueba paga una evaluación (nada de delta gratis), y
                    reinicia desde otra ciudad cuando llega a un óptimo local.
"""
import numpy as np

from problems import BudgetExhausted


def _two_opt_move(tour, i, k):
    """Invierte el tramo tour[i..k] (i < k)."""
    t = tour.copy()
    t[i:k + 1] = t[i:k + 1][::-1]
    return t


# =============================================================================
# Líneas base
# =============================================================================

def random_tours(budget, inst, rng):
    best, best_L = None, np.inf
    try:
        while True:
            t = rng.permutation(inst.n)
            L = budget(t)
            if L < best_L:
                best, best_L = t, L
    except BudgetExhausted:
        pass
    return best


def nearest_neighbour(D, start):
    n = len(D)
    visited = np.zeros(n, bool)
    tour = [start]
    visited[start] = True
    for _ in range(n - 1):
        d = np.where(visited, np.inf, D[tour[-1]])
        j = int(np.argmin(d))
        tour.append(j)
        visited[j] = True
    return np.array(tour)


def double_bridge(tour, rng):
    """Perturbación clásica de ILS: corta en 4 tramos A|B|C|D y arma A|C|B|D."""
    n = len(tour)
    a, b, c = sorted(rng.choice(np.arange(1, n), 3, replace=False))
    return np.concatenate([tour[:a], tour[b:c], tour[a:b], tour[c:]])


def nn_2opt(budget, inst, rng):
    """NN desde una ciudad al azar + 2-opt de primera mejora (cada vecino probado
    cuesta una evaluación). En óptimo local 2-opt: reinicia desde otra ciudad."""
    n = inst.n
    best, best_L = None, np.inf
    starts = rng.permutation(n)
    r = 0
    try:
        while True:
            if r < n:                      # primero: NN desde cada ciudad de inicio
                tour = nearest_neighbour(inst.D, int(starts[r]))
            else:                          # después: perturbación double-bridge del mejor
                tour = double_bridge(best, rng)
            r += 1
            L = budget(tour)
            improved = True
            while improved:
                improved = False
                for i in range(1, n - 1):
                    for k in range(i + 1, n):
                        cand = _two_opt_move(tour, i, k)
                        Lc = budget(cand)
                        if Lc < L - 1e-9:
                            tour, L, improved = cand, Lc, True
                            break
                    if improved:
                        break
            if L < best_L:
                best, best_L = tour, L
    except BudgetExhausted:
        pass
    return best


# =============================================================================
# GA para TSP — DESDE CERO
# =============================================================================

def order_crossover(p1, p2, rng):
    """OX: copia un tramo de p1 y completa con el orden de p2 (siempre válido)."""
    n = len(p1)
    a, b = sorted(rng.choice(n, 2, replace=False))
    child = -np.ones(n, dtype=int)
    child[a:b + 1] = p1[a:b + 1]
    used = np.zeros(n, bool)
    used[p1[a:b + 1]] = True
    fill = [c for c in np.roll(p2, -(b + 1)) if not used[c]]
    pos = [(b + 1 + k) % n for k in range(n - (b - a + 1))]
    child[pos] = fill
    return child


def ga_tsp(budget, inst, rng, pop_size=100, pc=0.9, pm=0.3, tournament=3, elite=2):
    n = inst.n
    P = [rng.permutation(n) for _ in range(pop_size)]
    fit = []
    try:
        for t in P:
            fit.append(budget(t))
        fit = np.array(fit)

        def pick():
            idx = rng.integers(pop_size, size=tournament)
            return P[idx[np.argmin(fit[idx])]]

        while True:
            order = np.argsort(fit)
            newP = [P[k] for k in order[:elite]]
            newF = [fit[k] for k in order[:elite]]
            while len(newP) < pop_size:
                a, b = pick(), pick()
                child = order_crossover(a, b, rng) if rng.random() < pc else a.copy()
                if rng.random() < pm:                         # mutación por inversión
                    i, k = sorted(rng.choice(n, 2, replace=False))
                    child = _two_opt_move(child, i, k)
                newF.append(budget(child))
                newP.append(child)
            P, fit = newP, np.array(newF)
    except BudgetExhausted:
        pass
    return None            # el mejor queda en budget.best


# =============================================================================
# Recocido simulado para TSP — DESDE CERO
# =============================================================================

def sa_tsp(budget, inst, rng, T_end_frac=1e-3, calib=200):
    n = inst.n
    tour = rng.permutation(n)
    try:
        L = budget(tour)
        deltas = []                                      # calibración de T0
        for _ in range(calib):
            i, k = sorted(rng.choice(n, 2, replace=False))
            deltas.append(abs(budget(_two_opt_move(tour, i, k)) - L))
        T = float(np.median(deltas)) + 1e-12
        decay = T_end_frac ** (1.0 / max(1, budget.remaining()))
        while True:
            i, k = sorted(rng.choice(n, 2, replace=False))
            cand = _two_opt_move(tour, i, k)
            Lc = budget(cand)
            if Lc <= L or rng.random() < np.exp(-(Lc - L) / T):
                tour, L = cand, Lc
            T *= decay
    except BudgetExhausted:
        pass
    return None


# =============================================================================
# ACO — adaptado de studios/week-11/swarm.py
# =============================================================================

def aco(budget, inst, rng, n_ants=20, alpha=1.0, beta=2.0, rho=0.1, Q=100.0,
        elitist=False):
    """Ant System (Dorigo 1996): P(i→j) ∝ τ^α·η^β; τ ← (1−ρ)τ + ΣΔτ.
    Igual que el studio; solo cambia la mecánica del muestreo (ruleta con cumsum
    sobre W = τ^α·η^β precalculada una vez por iteración)."""
    n, D = inst.n, inst.D
    tau = np.ones((n, n))
    with np.errstate(divide="ignore"):
        eta = np.where(D > 0, 1.0 / np.where(D > 0, D, 1), 0.0)
    best_tour, best_L = None, np.inf
    try:
        while True:
            W = (tau ** alpha) * (eta ** beta)
            tours = []
            for _ in range(n_ants):
                visited = np.zeros(n, bool)
                cur = int(rng.integers(n))
                tour = [cur]
                visited[cur] = True
                for _ in range(n - 1):
                    w = np.where(visited, 0.0, W[cur])
                    c = np.cumsum(w)
                    j = int(np.searchsorted(c, rng.random() * c[-1], side="right"))
                    j = min(j, n - 1)
                    while visited[j]:            # salvaguarda numérica
                        j = int(np.flatnonzero(~visited)[0])
                    tour.append(j)
                    visited[j] = True
                    cur = j
                tour = np.array(tour)
                L = budget(tour)
                tours.append((tour, L))
                if L < best_L:
                    best_tour, best_L = tour, L
            tau *= (1.0 - rho)                    # evaporación
            depositors = [(best_tour, best_L)] if elitist else tours
            for t, L in depositors:
                nxt = np.roll(t, -1)
                tau[t, nxt] += Q / L
                tau[nxt, t] += Q / L
    except BudgetExhausted:
        pass
    return best_tour


# =============================================================================
# ABC discreto para TSP — DESDE CERO (para el duelo hormigas vs abejas)
# =============================================================================

def abc_tsp(budget, inst, rng, n_sources=20, limit=None):
    """Mismo esqueleto que el ABC continuo: fuentes = tours; el "vecino" de una
    fuente es una inversión 2-opt cuyo tramo se elige guiado por otra fuente k
    (se invierte hasta la ciudad que en k sigue a la ciudad elegida, como en el
    operador de inversión guiada). Las exploradoras abandonan una fuente tras
    `limit` fallos y la reemplazan por un tour aleatorio."""
    n = inst.n
    limit = limit or n_sources * n // 2
    X = [rng.permutation(n) for _ in range(n_sources)]
    fx = np.full(n_sources, np.inf)
    trials = np.zeros(n_sources, dtype=int)

    def neighbour(i):
        k = int(rng.integers(n_sources - 1))
        k = k + 1 if k >= i else k
        tour = X[i]
        pos = np.empty(n, dtype=int)
        pos[tour] = np.arange(n)
        a = int(rng.integers(n))
        c = int(tour[a])
        pk = np.flatnonzero(X[k] == c)[0]
        c2 = int(X[k][(pk + 1) % n])                 # sucesor de c en la fuente k
        p1, p2 = pos[c] + 1, pos[c2]
        if p1 > p2:
            p1, p2 = p2, p1 - 1
        if p2 <= p1:                                  # ya son vecinos: inversión al azar
            p1, p2 = sorted(rng.choice(n, 2, replace=False))
        cand = _two_opt_move(tour, p1, p2)
        fc = budget(cand)
        if fc < fx[i]:
            X[i], fx[i], trials[i] = cand, fc, 0
        else:
            trials[i] += 1

    try:
        for i in range(n_sources):
            fx[i] = budget(X[i])
        while True:
            for i in range(n_sources):
                neighbour(i)
            fit = 1.0 / fx
            probs = fit / fit.sum()
            for _ in range(n_sources):
                neighbour(int(rng.choice(n_sources, p=probs)))
            worst = int(trials.argmax())
            if trials[worst] > limit:
                X[worst] = rng.permutation(n)
                trials[worst] = 0
                fx[worst] = budget(X[worst])
    except BudgetExhausted:
        pass
    return X[int(np.argmin(fx))]


ALGORITHMS = {
    "GA": ga_tsp,
    "SA": sa_tsp,
    "ACO": aco,
    "ABC": abc_tsp,
    "RS": random_tours,
    "NN+2opt": nn_2opt,
}


# =============================================================================
# Mejor tour conocido (referencia, NO compite: no respeta el presupuesto)
# =============================================================================

def two_opt_delta_local(D, tour):
    """2-opt con evaluación delta (rápido) hasta óptimo local."""
    n = len(tour)
    tour = tour.copy()
    improved = True
    while improved:
        improved = False
        for i in range(0, n - 1):
            a, b = tour[i], tour[i + 1]
            # vectorizado sobre k
            ks = np.arange(i + 2, n if i > 0 else n - 1)
            if len(ks) == 0:
                continue
            c = tour[ks]
            d = tour[(ks + 1) % n]
            delta = D[a, c] + D[b, d] - D[a, b] - D[c, d]
            m = int(np.argmin(delta))
            if delta[m] < -1e-10:
                k = ks[m]
                tour[i + 1:k + 1] = tour[i + 1:k + 1][::-1]
                improved = True
    return tour


def or_opt_local(D, tour):
    """Or-opt: mueve segmentos de 1–3 ciudades a la mejor posición."""
    n = len(tour)
    tour = list(tour)

    def length(t):
        t = np.asarray(t)
        return D[t, np.roll(t, -1)].sum()
    best = length(tour)
    improved = True
    while improved:
        improved = False
        for seg in (1, 2, 3):
            for i in range(n):
                s = [tour[(i + j) % n] for j in range(seg)]
                rest = [c for c in tour if c not in s]
                for p in range(len(rest)):
                    for cand_seg in (s, s[::-1]):
                        t = rest[:p] + cand_seg + rest[p:]
                        L = length(t)
                        if L < best - 1e-9:
                            tour, best, improved = t, L, True
                            break
                    if improved:
                        break
                if improved:
                    break
            if improved:
                break
    return np.array(tour)


def best_known_tour(inst, restarts=200, seed=0):
    rng = np.random.default_rng(seed)
    best, best_L = None, np.inf
    for r in range(restarts):
        start = nearest_neighbour(inst.D, r % inst.n) if r < inst.n else rng.permutation(inst.n)
        t = two_opt_delta_local(inst.D, start)
        t = or_opt_local(inst.D, t)
        t = two_opt_delta_local(inst.D, t)
        L = inst.length(t)
        if L < best_L:
            best, best_L = t, L
    return best, best_L
