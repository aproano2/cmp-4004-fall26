"""Continuous optimisers, all written from scratch on top of NumPy.

Every function has signature f(budget, rng, **params) and simply runs until the
Budget raises BudgetExhausted. Defaults are textbook values fixed BEFORE the
comparison; none of them was tuned on these instances.
"""
import numpy as np


def random_search(budget, rng):
    p = budget.problem
    while True:
        k = max(1, min(1000, budget.remaining))
        budget.batch(rng.uniform(p.lb, p.ub, (k, p.dim)))


def hill_climb(budget, rng, sigma0=0.1, tol=1e-9):
    """Baseline: (1+1) hill climber, 1/5th-success step control, random restarts."""
    p = budget.problem
    span = p.ub - p.lb
    up, down = 1.5, 1.5 ** -0.25
    while True:
        x = rng.uniform(p.lb, p.ub, p.dim)
        fx = budget(x)
        s = sigma0 * span
        while s > tol * span:
            y = np.clip(x + s * rng.standard_normal(p.dim), p.lb, p.ub)
            fy = budget(y)
            if fy < fx:
                x, fx = y, fy
                s = min(s * up, span)
            else:
                s *= down


def simulated_annealing(budget, rng, p0=0.8, t_ratio=1e-8, n_cal=100,
                        sigma0=0.1, window=50, target=0.4):
    """Cool a Metropolis search with Gaussian proposals inside the bounds."""
    problem = budget.problem
    lower, upper = problem.lb, problem.ub
    span = upper - lower
    sigma = sigma0 * span
    point = rng.uniform(lower, upper, problem.dim)
    cost = budget(point)

    def propose():
        displacement = sigma * rng.standard_normal(problem.dim)
        return np.clip(point + displacement, lower, upper)

    uphill_costs = []
    for _ in range(n_cal):
        increase = budget(propose()) - cost
        if increase > 0:
            uphill_costs.append(increase)
    typical_increase = np.median(uphill_costs) if uphill_costs else 1.0
    initial_temperature = typical_increase / -np.log(p0)

    search_evals = max(1, budget.remaining)
    step = 0
    while True:
        accepted = 0
        for _ in range(window):
            candidate = propose()
            candidate_cost = budget(candidate)
            increase = candidate_cost - cost
            temperature = initial_temperature * t_ratio ** (step / search_evals)
            step += 1
            if increase <= 0 or rng.random() < np.exp(-increase / temperature):
                point, cost = candidate, candidate_cost
                accepted += 1

        if accepted / window > target:
            sigma *= 1.2
        else:
            sigma /= 1.2
        sigma = min(max(sigma, 1e-10 * span), 0.5 * span)


def hill_climb_coordinate(budget, rng, patience_per_dim=50):
    """POST-HOC baseline: change ONE coordinate by a Gaussian step whose scale is
    drawn log-uniformly in [1e-8, 0.3] x range; accept improvements; restart after
    patience_per_dim * D consecutive failures."""
    p = budget.problem
    span = p.ub - p.lb
    while True:
        x = rng.uniform(p.lb, p.ub, p.dim)
        fx = budget(x)
        fails = 0
        while fails < patience_per_dim * p.dim:
            y = x.copy()
            j = rng.integers(p.dim)
            s = span * 10 ** rng.uniform(-8, np.log10(0.3))
            y[j] = min(max(y[j] + s * rng.standard_normal(), p.lb), p.ub)
            fy = budget(y)
            if fy < fx:
                x, fx, fails = y, fy, 0
            else:
                fails += 1


def genetic_algorithm(budget, rng, pop_size=50, tournament=3, pc=0.9,
                      eta_c=15.0, eta_m=20.0, elite=2):
    """Real-coded GA: tournament, SBX crossover, polynomial mutation, elitism."""
    p = budget.problem
    n_dim, span = p.dim, p.ub - p.lb
    X = rng.uniform(p.lb, p.ub, (pop_size, n_dim))
    F = budget.batch(X)
    n_child = pop_size - elite
    n_pair = (n_child + 1) // 2
    while True:
        cand = rng.integers(pop_size, size=(2 * n_pair, tournament))
        win = cand[np.arange(2 * n_pair), F[cand].argmin(axis=1)]
        a, b = X[win[:n_pair]], X[win[n_pair:]]
        u = rng.random((n_pair, n_dim))
        beta = np.where(u <= 0.5, (2 * u) ** (1 / (eta_c + 1)),
                        (1 / (2 * (1 - u))) ** (1 / (eta_c + 1)))
        cross = (rng.random((n_pair, 1)) < pc) & (rng.random((n_pair, n_dim)) < 0.5)
        beta = np.where(cross, beta, 1.0)
        C = np.vstack([0.5 * ((1 + beta) * a + (1 - beta) * b),
                       0.5 * ((1 - beta) * a + (1 + beta) * b)])[:n_child]
        u = rng.random(C.shape)
        delta = np.where(u < 0.5, (2 * u) ** (1 / (eta_m + 1)) - 1,
                         1 - (2 * (1 - u)) ** (1 / (eta_m + 1)))
        mutate = rng.random(C.shape) < 1.0 / n_dim
        C = np.clip(C + mutate * delta * span, p.lb, p.ub)
        FC = budget.batch(C)
        keep = np.argsort(F)[:elite]
        X = np.vstack([X[keep], C])
        F = np.concatenate([F[keep], FC])


def particle_swarm(budget, rng, swarm=40, w=0.729, c1=1.49445, c2=1.49445,
                   vmax_frac=0.2):
    """Global-best PSO (Clerc-Kennedy coefficients), synchronous updates."""
    p = budget.problem
    vmax = vmax_frac * (p.ub - p.lb)
    X = rng.uniform(p.lb, p.ub, (swarm, p.dim))
    V = rng.uniform(-vmax, vmax, X.shape)
    P, PF = X.copy(), budget.batch(X)
    while True:
        g = P[PF.argmin()]
        V = (w * V + c1 * rng.random(X.shape) * (P - X)
             + c2 * rng.random(X.shape) * (g - X))
        V = np.clip(V, -vmax, vmax)
        X = X + V
        out = (X < p.lb) | (X > p.ub)
        X = np.clip(X, p.lb, p.ub)
        V[out] = 0.0
        F = budget.batch(X)
        better = F < PF
        P[better], PF[better] = X[better], F[better]


def artificial_bee_colony(budget, rng, n_food=25, limit=None):
    """Karaboga's ABC: employed, onlooker and scout phases."""
    p = budget.problem
    limit = n_food * p.dim if limit is None else limit
    X = rng.uniform(p.lb, p.ub, (n_food, p.dim))
    F = budget.batch(X).copy()
    trials = np.zeros(n_food, dtype=int)

    def explore(i):
        k = rng.integers(n_food - 1)
        k += k >= i
        j = rng.integers(p.dim)
        v = X[i].copy()
        v[j] = min(max(v[j] + rng.uniform(-1, 1) * (v[j] - X[k, j]), p.lb), p.ub)
        fv = budget(v)
        if fv < F[i]:
            X[i], F[i], trials[i] = v, fv, 0
        else:
            trials[i] += 1

    while True:
        for i in range(n_food):
            explore(i)
        fit = 1.0 / (1.0 + np.maximum(F, 0.0))
        cdf = np.cumsum(fit / fit.sum())
        for _ in range(n_food):
            explore(min(int(np.searchsorted(cdf, rng.random())), n_food - 1))
        worst = int(trials.argmax())
        if trials[worst] > limit:
            X[worst] = rng.uniform(p.lb, p.ub, p.dim)
            F[worst] = budget(X[worst])
            trials[worst] = 0


ALGORITHMS = {
    "RandomSearch": random_search,
    "HillClimb-R": hill_climb,
    "GA": genetic_algorithm,
    "SA": simulated_annealing,
    "PSO": particle_swarm,
    "ABC": artificial_bee_colony,
}

# Added AFTER seeing the main results; reported separately, never mixed in.
POSTHOC = {
    "HC-coord": hill_climb_coordinate,
    "SA-target0.2": lambda budget, rng: simulated_annealing(budget, rng, target=0.2),
}
