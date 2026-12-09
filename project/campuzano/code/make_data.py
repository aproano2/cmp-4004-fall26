"""Genera data/words4.txt (si se da un .dic de Hunspell) e instancias con su verdad de referencia.

Uso: python make_data.py ["C:/Program Files/RStudio/resources/app/resources/dictionaries/en_US.dic"]
"""
import json
import random
import re
import sys

from ladder import ROOT, bfs, load_words, neighbors

DISTANCES = (2, 3, 4, 6)
PER_LEVEL = 25
DEV_PER_LEVEL = 3   # solo para elegir el prompt; disjunto del benchmark


def build_words(dic):
    lines = open(dic, encoding="utf-8", errors="ignore").read().split()
    words = sorted({w for l in lines if re.fullmatch(r"[a-z]{4}", w := l.split("/")[0])})
    (ROOT / "data" / "words4.txt").write_text("\n".join(words) + "\n")


def sample(words, rng, d, n, used):
    out, pool = [], sorted(words)
    while len(out) < n:
        start = rng.choice(pool)
        frontier, seen = [start], {start}
        for _ in range(d):   # capas BFS: lo que queda está exactamente a distancia d
            frontier = sorted({x for w in frontier for x in neighbors(w, words)} - seen)
            seen.update(frontier)
        if not frontier:
            continue
        goal = rng.choice(frontier)
        if (start, goal) in used:
            continue
        used.add((start, goal))
        out.append(dict(id=f"d{d}-{len(used):03d}", start=start, goal=goal, distance=d,
                        solution=bfs(start, goal, words)[0]))
    return out


if __name__ == "__main__":
    (ROOT / "data").mkdir(exist_ok=True)
    if len(sys.argv) > 1:
        build_words(sys.argv[1])
    words, rng, used = load_words(), random.Random(4004), set()
    for name, n in (("instances", PER_LEVEL), ("dev", DEV_PER_LEVEL)):
        data = [i for d in DISTANCES for i in sample(words, rng, d, n, used)]
        (ROOT / "data" / f"{name}.json").write_text(json.dumps(data, indent=1))
        print(name, len(data), "instancias; diccionario:", len(words))
