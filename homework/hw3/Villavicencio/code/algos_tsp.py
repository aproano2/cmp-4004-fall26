"""TSP optimisers, written from scratch.

SA, ABC, GA and the 2-opt baseline share one neighbourhood (segment reversal),
so differences between them come from search strategy rather than from moves.
City at position 0 stays fixed under reversal, which lists each 2-opt neighbour
exactly once: 1 <= i < j <= n-1, excluding the null move (1, n-1).
"""
import numpy as np


def move_stream(rng, n, chunk=4096):
    """Endless stream of uniformly random valid reversal moves."""
    while True:
        a = rng.integers(1, n, chunk)
        b = rng.integers(1, n, chunk)
        for i, j in zip(a.tolist(), b.tolist()):
            if i > j:
                i, j = j, i
            if i != j and not (i == 1 and j == n - 1):
                yield i, j


def reverse(tour, i, j):
    tour[i:j + 1] = tour[i:j + 1][::-1]


def random_search(budget, rng):
    n = budget.problem.n
    while True:
        k = max(1, min(1000, budget.remaining))
        budget.batch(rng.permuted(np.tile(np.arange(n), (k, 1)), axis=1))


def nearest_neighbour(D, start, rng=None, k=1):
    """Greedy construction; with k>1 picks at random among the k nearest."""
    left = set(range(len(D))) - {start}
    tour = [start]
    while left:
        row = D[tour[-1]]
        near = sorted(left, key=row.__getitem__)[:k]
        nxt = near[0] if k == 1 else near[rng.integers(len(near))]
        tour.append(nxt)
        left.remove(nxt)
    return tour


def nn_two_opt(budget, rng, k_random=3):
    """Baseline: multi-start nearest neighbour + first-improvement 2-opt."""
    p = budget.problem
    n = p.n
    moves = [(i, j) for i in range(1, n) for j in range(i + 1, n)
             if not (i == 1 and j == n - 1)]
    starts = rng.permutation(n).tolist()
    restart = 0
    while True:
        if restart < n:
            tour = nearest_neighbour(p.Dl, starts[restart])
        else:  # every deterministic start used: randomise the construction
            tour = nearest_neighbour(p.Dl, int(rng.integers(n)), rng, k_random)
        restart += 1
        f = budget(tour)
        improved = True
        while improved:
            improved = False
            for m in rng.permutation(len(moves)).tolist():
                i, j = moves[m]
                fn = budget.reversal(tour, f, i, j)
                if fn < f - 1e-10:
                    reverse(tour, i, j)
                    f, improved = fn, True


def simulated_annealing(budget, rng, p0=0.8, t_ratio=1e-3, n_cal=100):
    """Cool a Metropolis search over 2-opt neighbours of a TSP tour."""
    tour = rng.permutation(budget.problem.n).tolist()
    length = budget(tour)
    moves = move_stream(rng, len(tour))

    # Estimate the cost of an uphill move without moving the current tour.
    uphill_costs = []
    for _ in range(n_cal):
        i, j = next(moves)
        increase = budget.reversal(tour, length, i, j) - length
        if increase > 0:
            uphill_costs.append(increase)
    typical_increase = np.median(uphill_costs) if uphill_costs else 1.0
    initial_temperature = typical_increase / -np.log(p0)

    search_evals = max(1, budget.remaining)
    step = 0
    while True:
        i, j = next(moves)
        candidate_length = budget.reversal(tour, length, i, j)
        increase = candidate_length - length
        temperature = initial_temperature * t_ratio ** (step / search_evals)
        step += 1
        if increase > 0 and rng.random() >= np.exp(-increase / temperature):
            continue
        reverse(tour, i, j)
        length = candidate_length


def order_crossover(a, b, i, j):
    """OX: keep a[i..j]; fill the rest in the cyclic order of b."""
    n = len(a)
    segment = a[i:j + 1]
    used = set(segment)
    rest = [c for c in b[j + 1:] + b[:j + 1] if c not in used]
    tail = n - j - 1
    return rest[tail:] + segment + rest[:tail]


def genetic_algorithm(budget, rng, pop_size=100, tournament=3, pc=0.9,
                      pm=0.2, elite=2):
    """Permutation GA: tournament, order crossover, inversion mutation, elitism."""
    n = budget.problem.n
    pop = [rng.permutation(n).tolist() for _ in range(pop_size)]
    F = np.array([budget(t) for t in pop])
    moves = move_stream(rng, n)
    while True:
        order = np.argsort(F)[:elite]
        new_pop = [pop[i][:] for i in order]
        new_F = [F[i] for i in order]
        while len(new_pop) < pop_size:
            cand = rng.integers(pop_size, size=(2, tournament))
            a, b = (pop[row[F[row].argmin()]] for row in cand)
            if rng.random() < pc:
                i, j = sorted(rng.choice(n, 2, replace=False).tolist())
                child = order_crossover(a, b, i, j)
            else:
                child = a[:]
            if rng.random() < pm:
                reverse(child, *next(moves))
            new_F.append(budget(child))
            new_pop.append(child)
        pop, F = new_pop, np.array(new_F)


def artificial_bee_colony(budget, rng, n_food=25, limit=None, p_random=0.2):
    """Discrete ABC. The continuous update x_i + phi(x_i - x_k) becomes an
    inver-over style move: reverse a segment of source i so that it gains one
    edge present in partner source k (random reversal with prob. p_random)."""
    n = budget.problem.n
    limit = n_food * n if limit is None else limit
    X = [rng.permutation(n).tolist() for _ in range(n_food)]
    F = [budget(t) for t in X]
    trials = np.zeros(n_food, dtype=int)
    moves = move_stream(rng, n)

    def explore(s):
        k = int(rng.integers(n_food - 1))
        k += k >= s
        tour, partner = X[s], X[k]
        c = int(rng.integers(n))
        d = partner[(partner.index(c) + 1) % n]
        pc_, pd = tour.index(c), tour.index(d)
        if rng.random() < p_random or abs(pc_ - pd) in (1, n - 1):
            i, j = next(moves)
        elif pc_ < pd:
            i, j = pc_ + 1, pd
        else:
            i, j = pd + 1, pc_
        fn = budget.reversal(tour, F[s], i, j)
        if fn < F[s] - 1e-12:
            reverse(tour, i, j)
            F[s], trials[s] = fn, 0
        else:
            trials[s] += 1

    while True:
        for s in range(n_food):
            explore(s)
        fit = 1.0 / (1.0 + np.array(F))
        cdf = np.cumsum(fit / fit.sum())
        for _ in range(n_food):
            explore(min(int(np.searchsorted(cdf, rng.random())), n_food - 1))
        worst = int(trials.argmax())
        if trials[worst] > limit:
            X[worst] = rng.permutation(n).tolist()
            F[worst] = budget(X[worst])
            trials[worst] = 0


def ant_colony(budget, rng, n_ants=None, alpha=1.0, beta=2.0, rho=0.1,
               gbest_every=10):
    """MAX-MIN Ant System (no local search), ants built in parallel.
    NOTE: uses the distance matrix as heuristic information (white-box)."""
    p = budget.problem
    n = p.n
    m = n if n_ants is None else n_ants
    eta = 1.0 / (p.D + np.eye(n))
    np.fill_diagonal(eta, 0.0)
    heur = eta ** beta
    np.fill_diagonal(heur, 0.0)
    tau = np.ones((n, n))
    best_len, best_tour, it = np.inf, None, 0
    while True:
        W = tau ** alpha * heur
        k = max(1, min(m, budget.remaining))
        rows = np.arange(k)
        tours = np.empty((k, n), dtype=int)
        free = np.ones((k, n), dtype=bool)
        cur = rng.integers(n, size=k)
        tours[:, 0] = cur
        free[rows, cur] = False
        for step in range(1, n):
            P = W[cur] * free
            cdf = P.cumsum(axis=1)
            r = rng.random(k) * cdf[:, -1]
            cur = np.minimum((cdf <= r[:, None]).sum(axis=1), n - 1)
            bad = ~free[rows, cur]  # floating-point edge case
            if bad.any():
                cur[bad] = P[bad].argmax(axis=1)
            tours[:, step] = cur
            free[rows, cur] = False
        L = budget.batch(tours)
        it += 1
        ib = int(L.argmin())
        first = best_tour is None
        if L[ib] < best_len:
            best_len, best_tour = L[ib], tours[ib].copy()
        t_max = 1.0 / (rho * best_len)
        t_min = t_max / (2 * n)
        if first:
            tau[:] = t_max
        src, dist = ((best_tour, best_len) if it % gbest_every == 0
                     else (tours[ib], L[ib]))
        tau *= 1.0 - rho
        nxt = np.roll(src, -1)
        tau[src, nxt] += 1.0 / dist
        tau[nxt, src] = tau[src, nxt]
        np.clip(tau, t_min, t_max, out=tau)


def aco_no_pheromone(budget, rng):
    ant_colony(budget, rng, alpha=0.0)


def aco_no_heuristic(budget, rng):
    ant_colony(budget, rng, beta=0.0)


ALGORITHMS = {
    "RandomSearch": random_search,
    "NN+2opt": nn_two_opt,
    "GA": genetic_algorithm,
    "SA": simulated_annealing,
    "ACO": ant_colony,
    "ABC": artificial_bee_colony,
    # ablations (diagnostic only)
    "ACO-noPheromone": aco_no_pheromone,
    "ACO-noHeuristic": aco_no_heuristic,
}
