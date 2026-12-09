"""Sudoku / Killer Sudoku: puzzle model, verifier and instance generator.

A puzzle is a dict:
    {
      "id": str,
      "n": 4 | 6 | 9,             # side length
      "box": [rows, cols],        # box shape: 4->[2,2], 6->[2,3], 9->[3,3]
      "grid": [[int]*n]*n,        # 0 = empty
      "cages": [{"cells": [[r,c],...], "sum": int}, ...],   # [] for classic
      "solution": [[int]*n]*n,    # ground truth (unique)
      "level": str,
    }
Correctness is checked by `verify`, never by a language model.
"""
from __future__ import annotations

import random
from typing import Iterable

BOX = {4: (2, 2), 6: (2, 3), 9: (3, 3)}


# ---------------------------------------------------------------- structure
def units(n: int) -> list[list[tuple[int, int]]]:
    """All all-different groups: rows, columns, boxes."""
    br, bc = BOX[n]
    rows = [[(r, c) for c in range(n)] for r in range(n)]
    cols = [[(r, c) for r in range(n)] for c in range(n)]
    boxes = []
    for r0 in range(0, n, br):
        for c0 in range(0, n, bc):
            boxes.append([(r, c) for r in range(r0, r0 + br) for c in range(c0, c0 + bc)])
    return rows + cols + boxes


def peers(n: int) -> dict[tuple[int, int], set[tuple[int, int]]]:
    p = {(r, c): set() for r in range(n) for c in range(n)}
    for u in units(n):
        for cell in u:
            p[cell].update(x for x in u if x != cell)
    return p


# ---------------------------------------------------------------- verifier
def verify(puzzle: dict, answer) -> tuple[bool, str]:
    """Return (ok, reason). Checks shape, range, givens, units and cages."""
    n = puzzle["n"]
    if not isinstance(answer, list) or len(answer) != n:
        return False, "malformed"
    try:
        g = [[int(v) for v in row] for row in answer]
    except (TypeError, ValueError):
        return False, "malformed"
    if any(len(row) != n for row in g):
        return False, "malformed"
    if any(not 1 <= v <= n for row in g for v in row):
        return False, "out_of_range"
    for r in range(n):
        for c in range(n):
            given = puzzle["grid"][r][c]
            if given and g[r][c] != given:
                return False, "changed_given"
    for u in units(n):
        if len({g[r][c] for r, c in u}) != n:
            return False, "unit_violation"
    for cage in puzzle.get("cages", []):
        vals = [g[r][c] for r, c in cage["cells"]]
        if len(set(vals)) != len(vals) or sum(vals) != cage["sum"]:
            return False, "cage_violation"
    return True, "ok"


# ---------------------------------------------------------------- generator
def _random_full_grid(n: int, rng: random.Random) -> list[list[int]]:
    g = [[0] * n for _ in range(n)]
    pe = peers(n)
    cells = [(r, c) for r in range(n) for c in range(n)]

    def bt(i: int) -> bool:
        if i == len(cells):
            return True
        r, c = cells[i]
        used = {g[a][b] for a, b in pe[(r, c)]}
        vals = [v for v in range(1, n + 1) if v not in used]
        rng.shuffle(vals)
        for v in vals:
            g[r][c] = v
            if bt(i + 1):
                return True
        g[r][c] = 0
        return False

    bt(0)
    return g


def _random_cages(n: int, rng: random.Random, max_size: int, sol) -> list[list[tuple[int, int]]]:
    """Partition the grid into orthogonally connected cages of size 1..max_size."""
    unassigned = {(r, c) for r in range(n) for c in range(n)}
    cages = []
    order = sorted(unassigned)
    rng.shuffle(order)
    for start in order:
        if start not in unassigned:
            continue
        target = rng.randint(2, max_size)
        cage = [start]
        unassigned.discard(start)
        while len(cage) < target:
            frontier = [
                (r + dr, c + dc)
                for r, c in cage
                for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1))
                if (r + dr, c + dc) in unassigned
                and sol[r + dr][c + dc] not in {sol[a][b] for a, b in cage}
            ]
            if not frontier:
                break
            nxt = rng.choice(frontier)
            cage.append(nxt)
            unassigned.discard(nxt)
        cages.append(sorted(cage))
    return cages


def make_puzzle(n: int, clues: int, seed: int, killer: bool = False, level: str = "") -> dict:
    """Generate a puzzle with a unique solution and (about) `clues` givens.

    Clues are removed one at a time in random order; a removal is undone if it
    breaks uniqueness. If uniqueness forbids reaching `clues`, we stop above it
    and record the real count.
    """
    from solver import count_solutions  # local import to avoid a cycle

    rng = random.Random(seed)
    sol = _random_full_grid(n, rng)
    cages = []
    if killer:
        # cage digits must be distinct, so a cage is never bigger than n
        cages = [
            {"cells": [list(x) for x in cage], "sum": sum(sol[r][c] for r, c in cage)}
            for cage in _random_cages(n, rng, max_size=min(4, n), sol=sol)
        ]
    grid = [row[:] for row in sol]
    cells = [(r, c) for r in range(n) for c in range(n)]
    rng.shuffle(cells)
    filled = n * n
    for r, c in cells:
        if filled <= clues:
            break
        keep = grid[r][c]
        grid[r][c] = 0
        probe = {"n": n, "grid": grid, "cages": cages}
        if count_solutions(probe, limit=2) != 1:
            grid[r][c] = keep
        else:
            filled -= 1
    return {
        "id": f"{level or ('k' if killer else 'c')}{n}-s{seed}",
        "n": n,
        "box": list(BOX[n]),
        "grid": grid,
        "cages": cages,
        "solution": sol,
        "level": level,
        "clues": filled,
    }


# ---------------------------------------------------------------- text forms
def to_text(grid: Iterable[Iterable[int]]) -> str:
    return "\n".join(" ".join(str(v) if v else "." for v in row) for row in grid)


ORD = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth"]


def _cell_phrase(r: int, c: int, rng: random.Random) -> str:
    style = rng.randrange(4)
    if style == 0:
        return f"r{r + 1}c{c + 1}"
    if style == 1:
        return f"row {r + 1} col {c + 1}"
    if style == 2:
        return f"the {ORD[c]} cell of the {ORD[r]} row"
    return f"({r + 1},{c + 1})"


WORDS = ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]


def _cell_phrase_unseen(r: int, c: int, rng: random.Random) -> str:
    style = rng.randrange(3)
    if style == 0:
        return f"row {WORDS[r]}, column {WORDS[c]}"
    if style == 1:
        return f"the square in line {r + 1} at position {c + 1}"
    return f"R{r + 1}/C{c + 1}"


def to_natural_language(p: dict, seed: int = 0, phrasing: str = "seen") -> str:
    """Describe a puzzle in varied plain English (input for the LLM and hybrid arms).

    phrasing="seen"   : the templates the regex ablation was written against.
    phrasing="unseen" : different templates (held out from the regex author), used to
                        test whether the LLM front-end is worth more than a hand parser.
    """
    if phrasing == "unseen":
        return _nl_unseen(p, seed)
    rng = random.Random(f"nl-{p['id']}-{seed}")
    n = p["n"]
    br, bc = p["box"]
    kind = "Killer Sudoku" if p["cages"] else "Sudoku"
    out = [
        f"Here is a {n}x{n} {kind}. Rows are numbered 1-{n} from top to bottom and columns "
        f"1-{n} from left to right. Every row, every column and every {br}x{bc} box "
        f"(boxes are {br} rows tall and {bc} columns wide) must contain each digit 1-{n} exactly once."
    ]
    givens = [(r, c, v) for r, row in enumerate(p["grid"]) for c, v in enumerate(row) if v]
    rng.shuffle(givens)
    if givens:
        verbs = ["contains", "holds", "is", "has the digit"]
        parts = [f"{_cell_phrase(r, c, rng)} {rng.choice(verbs)} {v}" for r, c, v in givens]
        out.append("Already filled in: " + "; ".join(parts) + ".")
    else:
        out.append("No digits are given.")
    if p["cages"]:
        out.append("Cages (digits inside a cage never repeat):")
        templates = [
            "The cells {cells} add up to {s}.",
            "Cage of {k}: {cells}, total {s}.",
            "{cells} sum to {s}.",
            "A {k}-cell cage covering {cells} has sum {s}.",
        ]
        cages = list(p["cages"])
        rng.shuffle(cages)
        for cage in cages:
            cells = ", ".join(_cell_phrase(r, c, rng) for r, c in cage["cells"])
            out.append("- " + rng.choice(templates).format(cells=cells, s=cage["sum"], k=len(cage["cells"])))
    return "\n".join(out)


def _nl_unseen(p: dict, seed: int) -> str:
    rng = random.Random(f"nlu-{p['id']}-{seed}")
    n = p["n"]
    br, bc = p["box"]
    out = [
        f"Puzzle: a {'killer ' if p['cages'] else ''}sudoku on a {n} by {n} board, split into "
        f"blocks of {br} rows by {bc} columns. Lines are counted from the top, positions from "
        f"the left, both starting at 1. Each line, each column and each block uses the digits "
        f"1 to {n} once each."
    ]
    givens = [(r, c, v) for r, row in enumerate(p["grid"]) for c, v in enumerate(row) if v]
    rng.shuffle(givens)
    for r, c, v in givens:
        out.append(rng.choice([
            "In {cell} there is a {v}.",
            "A {v} has been placed in {cell}.",
            "{cell}: {v}.",
        ]).format(cell=_cell_phrase_unseen(r, c, rng), v=v))
    if not givens:
        out.append("The board starts completely empty.")
    cages = list(p["cages"])
    rng.shuffle(cages)
    for cage in cages:
        cells = " and ".join(_cell_phrase_unseen(r, c, rng) for r, c in cage["cells"])
        out.append(rng.choice([
            "Together, {cells} make {s} (no digit repeated).",
            "{s} is the total of {cells}, all different.",
            "Group: {cells} -> {s}.",
        ]).format(cells=cells, s=cage["sum"]))
    return "\n".join(out)
