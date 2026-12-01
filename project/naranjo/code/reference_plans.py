#!/usr/bin/env python3
"""Extrae los planes óptimos de referencia (ground truth) de la corrida clásica.

Toma el JSONL evaluado del enfoque clásico y escribe, por instancia, el largo
óptimo y un plan óptimo. Exige que cada instancia tenga al menos una fila
válida con status 'ok', y que todas las semillas den el mismo largo (BFS es
determinista; si no coinciden, algo anda mal y el script se detiene).

Uso, desde project/naranjo/:
    python code/reference_plans.py data/instances.json results/classical-evaluated.jsonl data/reference_plans.json
"""
import argparse
import json
from pathlib import Path


def build(instances, rows):
    ids = [inst['id'] for inst in instances]
    by_id = {}
    for row in rows:
        if row.get('arm') != 'classical':
            raise ValueError(f'fila de otro enfoque: {row.get("arm")}')
        if not (row['status'] == 'ok' and row['valid']):
            raise ValueError(f'{row["instance_id"]} semilla {row["seed"]}: '
                             f'{row["status"]}, valid={row["valid"]}')
        by_id.setdefault(row['instance_id'], []).append(row)
    missing = [i for i in ids if i not in by_id]
    if missing:
        raise ValueError(f'instancias sin plan de referencia: {missing}')
    reference = {}
    for identifier in ids:
        group = by_id[identifier]
        lengths = {len(r['plan']['actions']) for r in group}
        if len(lengths) != 1:
            raise ValueError(f'{identifier}: largos distintos entre semillas {sorted(lengths)}')
        first = min(group, key=lambda r: r['seed'])
        reference[identifier] = {'level': first['level'], 'optimal_length': lengths.pop(),
                                 'plan': first['plan']}
    return reference


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('instances', type=Path)
    parser.add_argument('evaluated', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args(argv)
    instances = json.loads(args.instances.read_text(encoding='utf-8'))
    rows = [json.loads(line) for line in args.evaluated.read_text(encoding='utf-8').splitlines()]
    reference = build(instances, rows)
    with args.output.open('xb') as f:
        f.write((json.dumps(reference, indent=2) + '\n').encode('utf-8'))
    print(f'{len(reference)} planes de referencia -> {args.output}')


if __name__ == '__main__':
    main()
