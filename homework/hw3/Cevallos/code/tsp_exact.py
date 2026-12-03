"""Proven TSP optimum via integer programming (HiGHS) with lazy subtour cuts.
Used only to report optimality gaps; no optimiser ever sees it."""
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse.csgraph import connected_components


def solve(D):
    n = len(D)
    I, J = np.triu_indices(n, 1)
    cost = D[I, J]
    deg = np.array([(I == v) | (J == v) for v in range(n)], dtype=float)
    cons = [LinearConstraint(deg, 2, 2)]
    while True:
        res = milp(cost, integrality=np.ones(len(cost)), bounds=Bounds(0, 1),
                   constraints=cons, options={"mip_rel_gap": 0})
        assert res.success, res.message
        on = res.x > 0.5
        A = np.zeros((n, n))
        A[I[on], J[on]] = A[J[on], I[on]] = 1
        k, label = connected_components(A, directed=False)
        if k == 1:
            break
        for c in range(k):
            S = label == c
            cons.append(LinearConstraint((S[I] != S[J]).astype(float), 2, np.inf))
    tour, prev = [0], -1
    while len(tour) < n:
        nxt = [v for v in np.flatnonzero(A[tour[-1]]) if v != prev][0]
        prev = tour[-1]
        tour.append(int(nxt))
    length = float(sum(D[tour[i - 1], tour[i]] for i in range(n)))
    return length, tour
