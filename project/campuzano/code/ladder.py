"""Núcleo clásico: grafo de palabras, BFS y verificador. No usa ningún LLM."""
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LETTERS = "abcdefghijklmnopqrstuvwxyz"


def load_words():
    return frozenset((ROOT / "data" / "words4.txt").read_text().split())


def neighbors(w, words):
    """Palabras del diccionario a una sola letra de w, en orden alfabético."""
    return sorted(
        n for i in range(len(w)) for c in LETTERS
        if c != w[i] and (n := w[:i] + c + w[i + 1:]) in words
    )


def bfs(start, goal, words):
    """Camino más corto (completo y óptimo: todas las aristas cuestan 1). -> (camino | None, expandidos)"""
    parent, queue, expanded = {start: None}, deque([start]), 0
    while queue:
        w = queue.popleft()
        if w == goal:
            path = []
            while w is not None:
                path.append(w)
                w = parent[w]
            return path[::-1], expanded
        expanded += 1
        for n in neighbors(w, words):
            if n not in parent:
                parent[n] = w
                queue.append(n)
    return None, expanded


def check(path, start, goal, words):
    """'ok' o la primera regla que rompe el camino (la taxonomía de fallos)."""
    if len(path) < 2:
        return "formato"
    if path[0] != start:
        return "inicio_incorrecto"
    for a, b in zip(path, path[1:]):
        if b not in words:
            return "palabra_inexistente"
        if len(a) != len(b) or sum(x != y for x, y in zip(a, b)) != 1:
            return "salto_ilegal"
    if path[-1] != goal:
        return "no_llega"
    return "ok"
