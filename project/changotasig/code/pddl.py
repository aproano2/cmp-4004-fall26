"""Translate JSON logistics instances to PDDL problems and pyperplan plans back to JSON.

The domain is data/logistics-domain.pddl. PDDL names are case-insensitive, so the
original names are prefixed by type and must be lowercase identifiers; this keeps
location "t1" distinct from truck "t1" and makes plan translation unambiguous.
"""
import re
from pathlib import Path

DOMAIN_PATH = Path(__file__).resolve().parent.parent / 'data' / 'logistics-domain.pddl'
NAME = re.compile(r'^[a-z][a-z0-9_]*$')
PREFIX = {'location': 'loc-', 'truck': 'truck-', 'package': 'pkg-'}


def pddl_name(kind, name):
    if not isinstance(name, str) or not NAME.match(name):
        raise ValueError(f'{kind} name {name!r} must match {NAME.pattern}')
    return PREFIX[kind] + name


def to_problem(instance, name='logistics'):
    """Return the PDDL problem text for one JSON instance."""
    loc = lambda x: pddl_name('location', x)
    trk = lambda x: pddl_name('truck', x)
    pkg = lambda x: pddl_name('package', x)
    capacity = instance['capacity']
    if not isinstance(capacity, int) or capacity < 1:
        raise ValueError('capacity must be a positive integer')
    levels = [f'n{i}' for i in range(capacity + 1)]
    objects = ([f'{loc(l)} - location' for l in instance['locations']]
               + [f'{trk(t)} - truck' for t in sorted(instance['trucks'])]
               + [f'{pkg(p)} - package' for p in sorted(instance['packages'])]
               + [f'{n} - level' for n in levels])
    init = []
    for a, b in instance['roads']:
        if a != b:
            init += [f'(road {loc(a)} {loc(b)})', f'(road {loc(b)} {loc(a)})']
    init += [f'(truck-at {trk(t)} {loc(l)})' for t, l in sorted(instance['trucks'].items())]
    init += [f'(load-level {trk(t)} n0)' for t in sorted(instance['trucks'])]
    init += [f'(next {levels[i]} {levels[i + 1]})' for i in range(capacity)]
    init += [f"(pkg-at {pkg(p)} {loc(v['origin'])})" for p, v in sorted(instance['packages'].items())]
    goal = [f"(pkg-at {pkg(p)} {loc(v['destination'])})" for p, v in sorted(instance['packages'].items())]
    join = '\n    '.join
    return (f'(define (problem {name})\n  (:domain logistics-capacity)\n'
            f'  (:objects\n    {join(objects)})\n'
            f'  (:init\n    {join(sorted(set(init), key=init.index))})\n'
            f'  (:goal (and\n    {join(goal)})))\n')


def strip(prefix, token):
    if not token.startswith(prefix):
        raise ValueError(f'expected {prefix}... but got {token!r}')
    return token[len(prefix):]


def op_to_action(op_name):
    """Translate a pyperplan operator name such as '(load truck-t1 pkg-p1 loc-a n0 n1)'."""
    kind, *args = op_name.strip('()').split()
    if kind == 'drive':
        t, a, b = args
        return {'action': 'drive', 'truck': strip('truck-', t),
                'from': strip('loc-', a), 'to': strip('loc-', b)}
    if kind in ('load', 'unload'):
        t, p, l = args[:3]
        return {'action': kind, 'truck': strip('truck-', t),
                'package': strip('pkg-', p), 'location': strip('loc-', l)}
    raise ValueError(f'unknown operator {op_name!r}')
