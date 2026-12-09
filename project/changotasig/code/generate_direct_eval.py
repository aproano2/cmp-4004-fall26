#!/usr/bin/env python3
"""Generate the provisional direct-arm development dataset (seed 4004)."""
import json
import random
from pathlib import Path


def generate():
    rng = random.Random(4004)
    instances = []
    for level in range(1, 5):
        for number in range(1, 26):
            count = level + 2
            locations = [chr(ord('a') + i) for i in range(count)]
            # A randomly labelled tree guarantees connectivity. Extra edges vary routes.
            order = rng.sample(locations, count)
            edges = {tuple(sorted((order[i], order[rng.randrange(i)]))) for i in range(1, count)}
            candidates = [(a, b) for i, a in enumerate(locations) for b in locations[i + 1:]
                          if (a, b) not in edges]
            rng.shuffle(candidates)
            edges.update(candidates[:rng.randrange(min(len(candidates), level) + 1)])
            packages = {}
            for p in range(1, level + 1):
                origin, destination = rng.sample(locations, 2)
                packages[f'p{p}'] = {'origin': origin, 'destination': destination}
            instances.append({'id': f'provisional-l{level}-{number:02}', 'level': level,
                              'locations': locations, 'roads': [list(e) for e in sorted(edges)],
                              'trucks': {f't{i}': rng.choice(locations) for i in range(1, 2 + (level >= 3))},
                              'capacity': 1 if level <= 2 else 2, 'packages': packages})
    return instances


if __name__ == '__main__':
    path = Path(__file__).resolve().parent.parent / 'data' / 'direct-eval.json'
    with path.open('x', encoding='utf-8') as f:
        json.dump(generate(), f, indent=2)
        f.write('\n')
