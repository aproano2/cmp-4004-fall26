#!/usr/bin/env python3
"""Convierte instancias JSON en problemas PDDL y planes PDDL en planes JSON.

El dominio está en data/pddl/domain.pddl. Cada instancia produce un archivo
data/pddl/{id}.pddl. La capacidad se modela con niveles de carga n0..nC.

Uso, desde project/naranjo/:
    python code/to_pddl.py data/instances.json data/pddl
"""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOMAIN_FILE = ROOT / 'data' / 'pddl' / 'domain.pddl'
DOMAIN_NAME = 'logistics-capacity'
NAME = re.compile(r'^[a-z][a-z0-9_-]*$')


def level_names(capacity):
    return [f'n{i}' for i in range(capacity + 1)]


def check_names(instance):
    names = (list(instance['locations']) + list(instance['trucks'])
             + list(instance['packages']) + level_names(instance['capacity']))
    bad = [n for n in names if not NAME.match(n)]
    if bad:
        raise ValueError(f'nombres no válidos en PDDL: {bad}')
    if len(set(names)) != len(names):
        raise ValueError('hay nombres repetidos entre tipos de objetos')


def problem_pddl(instance):
    """Texto PDDL del problema; los hechos se ordenan para que sea determinista."""
    check_names(instance)
    levels = level_names(instance['capacity'])
    trucks = sorted(instance['trucks'])
    packages = sorted(instance['packages'])
    objects = [
        ' '.join(trucks) + ' - truck',
        ' '.join(packages) + ' - package',
        ' '.join(instance['locations']) + ' - location',
        ' '.join(levels) + ' - level',
    ]
    init = []
    for a, b in sorted(instance['roads']):
        init += [f'(road {a} {b})', f'(road {b} {a})']
    init += [f'(next {levels[i]} {levels[i + 1]})' for i in range(len(levels) - 1)]
    for t in trucks:
        init += [f'(truck-at {t} {instance["trucks"][t]})', f'(load-level {t} {levels[0]})']
    init += [f'(pkg-at {p} {instance["packages"][p]["origin"]})' for p in packages]
    goal = [f'(pkg-at {p} {instance["packages"][p]["destination"]})' for p in packages]
    lines = [f'(define (problem {instance["id"]})',
             f'  (:domain {DOMAIN_NAME})',
             '  (:objects',
             *[f'    {o}' for o in objects],
             '  )',
             '  (:init',
             *[f'    {f}' for f in init],
             '  )',
             '  (:goal (and',
             *[f'    {g}' for g in goal],
             '  ))',
             ')']
    return '\n'.join(lines) + '\n'


def action_from_pddl(op_name):
    """'(load t1 p1 a n0 n1)' -> acción JSON del formato compartido."""
    parts = op_name.strip().strip('()').split()
    if not parts:
        raise ValueError(f'operador vacío: {op_name!r}')
    kind, args = parts[0].lower(), parts[1:]
    if kind == 'drive' and len(args) == 3:
        return {'action': 'drive', 'truck': args[0], 'from': args[1], 'to': args[2]}
    if kind in ('load', 'unload') and len(args) == 5:
        return {'action': kind, 'truck': args[0], 'package': args[1], 'location': args[2]}
    raise ValueError(f'operador desconocido: {op_name!r}')


def plan_from_pddl(op_names):
    """Lista de nombres de operadores (p. ej. op.name de pyperplan) -> plan JSON."""
    return {'actions': [action_from_pddl(name) for name in op_names]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('instances', type=Path)
    parser.add_argument('output_dir', type=Path)
    args = parser.parse_args(argv)
    instances = json.loads(args.instances.read_text(encoding='utf-8'))
    if isinstance(instances, dict):
        instances = [instances]
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for inst in instances:
        path = args.output_dir / f'{inst["id"]}.pddl'
        with path.open('xb') as f:  # nunca sobrescribe; LF en cualquier sistema
            f.write(problem_pddl(inst).encode('utf-8'))
    print(f'{len(instances)} problemas -> {args.output_dir}')


if __name__ == '__main__':
    main()
