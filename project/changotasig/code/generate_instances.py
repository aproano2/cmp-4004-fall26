#!/usr/bin/env python3
"""Genera el conjunto de instancias compartido por los tres enfoques.

Parámetros de la propuesta: 4 ubicaciones conectadas, 2 camiones, capacidad 2
por camión y 25 instancias por nivel. El nivel es el número de paquetes.

Cada instancia tiene su propia semilla, derivada de (semilla base, paquetes,
índice). Por eso las instancias de un nivel no cambian si se agregan, quitan o
modifican otros niveles: si el piloto de BFS obliga a cambiar el último nivel,
los demás se conservan y los resultados ya obtenidos siguen siendo válidos.

Toda instancia es resoluble: el grafo es conexo (árbol aleatorio más aristas
extra), así que cualquier camión puede llegar a cualquier ubicación, y la
capacidad es al menos 1.

Uso, desde project/naranjo/:
    python3 code/generate_instances.py --packages 2 4 6 7
"""
import argparse
import hashlib
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE_SEED = 4004
N_LOCATIONS = 4
N_TRUCKS = 2
CAPACITY = 2
PER_LEVEL = 25


def make_instance(n_packages, index, base_seed=BASE_SEED, attempt=0):
    """Instancia determinista para (semilla base, paquetes, índice, intento)."""
    rng = random.Random(f'{base_seed}-{n_packages}-{index}-{attempt}')
    locations = [chr(ord('a') + i) for i in range(N_LOCATIONS)]
    # Árbol aleatorio etiquetado: garantiza conectividad.
    order = rng.sample(locations, N_LOCATIONS)
    edges = {tuple(sorted((order[i], order[rng.randrange(i)]))) for i in range(1, N_LOCATIONS)}
    # Entre 0 y todas las aristas restantes, para variar las rutas.
    extra = [(a, b) for i, a in enumerate(locations) for b in locations[i + 1:]
             if (a, b) not in edges]
    rng.shuffle(extra)
    edges.update(extra[:rng.randrange(len(extra) + 1)])
    trucks = {f't{i}': rng.choice(locations) for i in range(1, N_TRUCKS + 1)}
    packages = {}
    for p in range(1, n_packages + 1):
        origin, destination = rng.sample(locations, 2)  # origen != destino
        packages[f'p{p}'] = {'origin': origin, 'destination': destination}
    return {'id': f'p{n_packages}-{index:02d}', 'level': n_packages,
            'locations': locations, 'roads': [list(e) for e in sorted(edges)],
            'trucks': trucks, 'capacity': CAPACITY, 'packages': packages}


def content_key(instance):
    """Contenido sin id ni nivel, para detectar instancias repetidas."""
    body = {k: v for k, v in instance.items() if k not in ('id', 'level')}
    return json.dumps(body, sort_keys=True)


def generate_level(n_packages, per_level=PER_LEVEL, base_seed=BASE_SEED):
    """Genera un nivel sin instancias repetidas (reintenta con otro intento)."""
    seen, instances = set(), []
    for index in range(1, per_level + 1):
        attempt = 0
        while True:
            instance = make_instance(n_packages, index, base_seed, attempt)
            key = content_key(instance)
            if key not in seen:
                break
            attempt += 1
        seen.add(key)
        instances.append(instance)
    return instances


def generate(levels, per_level=PER_LEVEL, base_seed=BASE_SEED):
    if len(set(levels)) != len(levels) or any(n < 1 for n in levels):
        raise ValueError('los niveles deben ser enteros positivos distintos')
    return [inst for n in sorted(levels) for inst in generate_level(n, per_level, base_seed)]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--packages', type=int, nargs='+', required=True,
                        help='número de paquetes de cada nivel, p. ej. 2 4 6 7')
    parser.add_argument('--per-level', type=int, default=PER_LEVEL)
    parser.add_argument('--seed', type=int, default=BASE_SEED)
    parser.add_argument('--output', type=Path, default=ROOT / 'data' / 'instances.json')
    args = parser.parse_args(argv)
    instances = generate(args.packages, args.per_level, args.seed)
    data = (json.dumps(instances, indent=2) + '\n').encode('utf-8')
    # Modo binario: mismos bytes (saltos LF) y mismo hash en Windows, Linux y macOS.
    with args.output.open('xb') as f:  # 'x' = nunca sobrescribe
        f.write(data)
    digest = hashlib.sha256(data).hexdigest()
    print(f'{len(instances)} instancias -> {args.output}')
    print(f'sha256 {digest}')


if __name__ == '__main__':
    main()
