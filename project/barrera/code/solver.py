"""Classical arm: CSP solver with AC-3 preprocessing and MAC backtracking + MRV.

Variables : one per cell, domain {1..n} (or the given digit).
Constraints:
  * binary  x != y for every pair of peers (row, column, box)
  * n-ary   cage: digits distinct and sum == target (Killer only)

Guarantee: sound and complete. If the puzzle has a solution, `solve` returns one
and it satisfies every constraint; if it has none, `solve` returns None. This
holds for any input that is a well-formed CSP. No claim is made about runtime
(Sudoku of general size is NP-complete); we report node counts instead.
"""
from __future__ import annotations

import time
from collections import deque

from sudoku import peers

Cell = tuple[int, int]


class Stats:
    def __init__(self):
        self.nodes = 0          # assignments tried
        self.revisions = 0      # AC-3 / propagation revisions
        self.backtracks = 0


# ---------------------------------------------------------------- cages
def _cage_supported(domains, cage_cells, target, cell, value) -> bool:
    """Is there an all-different completion of the cage with sum == target
    in which `cell` takes `value`?"""
    others = [x for x in cage_cells if x != cell]
    need = target - value

    def search(i, used, remaining):
        if i == len(others):
            return remaining == 0
        # quick bound: smallest / largest possible remaining sums
        for v in sorted(domains[others[i]]):
            if v in used or v > remaining:
                continue
            if search(i + 1, used | {v}, remaining - v):
                return True
        return False

    return need >= 0 and search(0, {value}, need)


def _revise_cage(domains, cage, stats) -> list[Cell] | None:
    """Generalized arc consistency for one cage. Returns changed cells or None on wipe-out."""
    changed = []
    cells = [tuple(x) for x in cage["cells"]]
    for cell in cells:
        stats.revisions += 1
        keep = {v for v in domains[cell] if _cage_supported(domains, cells, cage["sum"], cell, v)}
        if keep != domains[cell]:
            if not keep:
                return None
            domains[cell] = keep
            changed.append(cell)
    return changed


# ---------------------------------------------------------------- propagation
def _propagate(domains, queue, pe, cages_of, stats, use_ac3=True) -> bool:
    """AC-3 over != arcs plus GAC on cages. `queue` holds cells whose domain changed."""
    if not use_ac3:
        # forward checking only: remove assigned values from peers once
        for cell in list(queue):
            if len(domains[cell]) == 1:
                (v,) = domains[cell]
                for p in pe[cell]:
                    if v in domains[p]:
                        stats.revisions += 1
                        domains[p] = domains[p] - {v}
                        if not domains[p]:
                            return False
            for cage in cages_of.get(cell, ()):  # forward-check cages once, no queue
                if _revise_cage(domains, cage, stats) is None:
                    return False
        return True
    q = deque(queue)
    while q:
        cell = q.popleft()
        if len(domains[cell]) == 1:
            (v,) = domains[cell]
            for p in pe[cell]:
                if v in domains[p]:
                    stats.revisions += 1
                    domains[p] = domains[p] - {v}
                    if not domains[p]:
                        return False
                    q.append(p)
        for ci in cages_of.get(cell, ()):
            changed = _revise_cage(domains, ci, stats)
            if changed is None:
                return False
            q.extend(changed)
    return True


def _initial_domains(p):
    n = p["n"]
    full = frozenset(range(1, n + 1))
    return {
        (r, c): ({p["grid"][r][c]} if p["grid"][r][c] else set(full))
        for r in range(n)
        for c in range(n)
    }


def _search(p, find_limit=1, use_ac3=True, use_mrv=True, time_limit=None):
    n = p["n"]
    pe = peers(n)
    cages_of = {}
    for cage in p.get("cages", []):
        for x in cage["cells"]:
            cages_of.setdefault(tuple(x), []).append(cage)
    stats = Stats()
    domains = _initial_domains(p)
    if not _propagate(domains, list(domains), pe, cages_of, stats, use_ac3):
        return [], stats
    solutions = []
    deadline = time.time() + time_limit if time_limit else None
    order = sorted(domains)

    # a cell counts as decided once it is a given or the search assigned it;
    # with full AC-3 a singleton domain is also decided (its value was propagated).
    given = {(r, c) for r in range(n) for c in range(n) if p["grid"][r][c]}

    def pick(doms, assigned):
        open_cells = [c for c in order if c not in assigned and (len(doms[c]) > 1 or not use_ac3)]
        if not open_cells:
            return None
        if use_mrv:
            return min(open_cells, key=lambda c: len(doms[c]))
        return open_cells[0]

    def bt(doms, assigned):
        if deadline and time.time() > deadline:
            raise TimeoutError
        cell = pick(doms, assigned)
        if cell is None:
            solutions.append([[next(iter(doms[(r, c)])) for c in range(n)] for r in range(n)])
            return len(solutions) >= find_limit
        for v in sorted(doms[cell]):
            stats.nodes += 1
            new = {k: set(s) for k, s in doms.items()}
            new[cell] = {v}
            if _propagate(new, [cell], pe, cages_of, stats, use_ac3):
                if bt(new, assigned | {cell}):
                    return True
            stats.backtracks += 1
        return False

    bt(domains, given)
    return solutions, stats


def solve(p, use_ac3=True, use_mrv=True, time_limit=None):
    """Return (solution or None, stats)."""
    sols, stats = _search(p, 1, use_ac3, use_mrv, time_limit)
    return (sols[0] if sols else None), stats


def count_solutions(p, limit=2) -> int:
    sols, _ = _search(p, limit)
    return len(sols)
