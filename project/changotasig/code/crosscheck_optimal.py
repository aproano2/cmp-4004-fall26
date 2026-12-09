#!/usr/bin/env python3
"""Verificación cruzada de los largos óptimos con dos BFS independientes.

Compara data/reference_plans.json (BFS propio sobre PDDL, classical_pddl.py)
con el archivo --ground-truth de code/classical.py (BFS de Andrés directo sobre
el JSON). Son implementaciones y representaciones distintas del mismo problema:
si coinciden en todas las instancias, es evidencia de que el modelo PDDL
representa bien el problema y de que ambos BFS son correctos.

Uso, desde project/naranjo/:
    python code/crosscheck_optimal.py data/reference_plans.json results/crosscheck-bfs-json-optimal.json results/crosscheck-optimal.json

Termina con código 1 si hay alguna diferencia o falta alguna instancia.
"""
import argparse
import json
import sys
from pathlib import Path


def compare(reference, other):
    """reference: {id: {'optimal_length': n, ...}}; other: {id: n o None}."""
    ids = sorted(set(reference) | set(other))
    rows = []
    for identifier in ids:
        ours = reference.get(identifier, {}).get('optimal_length')
        theirs = other.get(identifier)
        rows.append({'instance_id': identifier, 'level': reference.get(identifier, {}).get('level'),
                     'bfs_pddl': ours, 'bfs_json': theirs,
                     'match': ours is not None and ours == theirs})
    return {'instances': len(rows), 'matches': sum(r['match'] for r in rows),
            'mismatches': [r for r in rows if not r['match']], 'rows': rows}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('reference', type=Path, help='data/reference_plans.json')
    parser.add_argument('other', type=Path, help='--ground-truth de code/classical.py')
    parser.add_argument('output', type=Path, help='JSON nuevo con el resultado (no sobrescribe)')
    args = parser.parse_args(argv)
    result = compare(json.loads(args.reference.read_text(encoding='utf-8')),
                     json.loads(args.other.read_text(encoding='utf-8')))
    with args.output.open('xb') as f:
        f.write((json.dumps(result, indent=2) + '\n').encode('utf-8'))
    print(f"{result['matches']}/{result['instances']} instancias con el mismo largo óptimo")
    for row in result['mismatches']:
        print(f"  DIFERENCIA {row['instance_id']}: pddl={row['bfs_pddl']} json={row['bfs_json']}")
    return 0 if not result['mismatches'] else 1


if __name__ == '__main__':
    sys.exit(main())
