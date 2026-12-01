#!/usr/bin/env python3
"""Enfoque clásico: búsqueda en anchura (BFS) propia sobre la tarea STRIPS.

pyperplan solo lee el PDDL y lo instancia (parser + grounding). La búsqueda es
nuestra: cola FIFO, conjunto de visitados con punteros al padre, prueba de meta
al generar y límite de tiempo.

Garantía: cada acción cuesta 1 y el espacio de estados es finito. BFS genera
los estados en orden de profundidad no decreciente, así que el primer estado
meta generado está a la menor profundidad posible: si BFS termina dentro del
límite, el plan tiene el menor número de acciones. Si se agota el espacio de
estados sin meta, la instancia no tiene plan (prueba por exhaustión). Si se
alcanza el límite de tiempo, no se garantiza nada.

La garantía es respecto al modelo PDDL: si el dominio o el problema modelan
mal el mundo, el plan óptimo es de otro problema. Por eso todo plan se revisa
después con el verificador independiente (evaluate_direct.py).

Uso, desde project/naranjo/:
    python code/classical_pddl.py data/instances.json --output results/classical.jsonl
    python code/classical_pddl.py data/instances.json --levels 7 --output results/pilot-bfs-7.jsonl
"""
import argparse
import json
import platform
import time
from collections import deque
from pathlib import Path

from to_pddl import plan_from_pddl

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DOMAIN = ROOT / 'data' / 'pddl' / 'domain.pddl'


def ground_task(domain_file, problem_file):
    """Lee e instancia el PDDL con pyperplan. Devuelve su objeto Task."""
    from pyperplan import grounding
    from pyperplan.pddl.parser import Parser
    parser = Parser(str(domain_file), str(problem_file))
    domain = parser.parse_domain()
    problem = parser.parse_problem(domain)
    return grounding.ground(problem)


def encode(task):
    """Pasa la tarea a bits: cada hecho es un bit y cada estado un entero.

    Comprobar precondiciones y aplicar efectos se vuelve aritmética de bits,
    y un entero ocupa mucho menos memoria que un frozenset de textos. Es la
    misma tarea STRIPS: no depende del dominio.

    Cada operador queda como (nombre, pre, add, del) en bits y se indexa por
    una de sus precondiciones, la menos compartida, para revisar solo los
    operadores que pueden aplicarse a los hechos presentes en el estado.
    """
    facts = set(task.initial_state) | set(task.goals)
    for op in task.operators:
        facts |= op.preconditions | op.add_effects | op.del_effects
    bit = {fact: 1 << i for i, fact in enumerate(sorted(facts))}
    mask = lambda fs: sum(bit[f] for f in fs)
    count = {}
    for op in task.operators:
        for fact in op.preconditions:
            count[fact] = count.get(fact, 0) + 1
    by_bit, always = {}, []
    for op in task.operators:
        coded = (op.name, mask(op.preconditions), mask(op.add_effects), mask(op.del_effects))
        if op.preconditions:
            key = min(op.preconditions, key=lambda f: (count[f], f))
            by_bit.setdefault(bit[key], []).append(coded)
        else:
            always.append(coded)
    return mask(task.initial_state), mask(task.goals), by_bit, always


def bfs(task, time_limit, check_every=1000):
    """BFS sobre una tarea con initial_state, goals y operators.

    Cada operador tiene name, preconditions, add_effects y del_effects
    (conjuntos de hechos), como los de pyperplan.

    Devuelve un dict con status ('ok', 'no_plan' o 'timeout'), plan (lista de
    nombres de operadores o None) y estadísticas de la búsqueda.
    """
    start = time.perf_counter()
    initial, goals, by_bit, always = encode(task)
    stats = {'expanded': 0, 'generated': 1, 'max_frontier': 1}

    def result(status, plan, parent):
        stats['stored'] = len(parent)
        stats['search_seconds'] = time.perf_counter() - start
        return {'status': status, 'plan': plan, **stats}

    parent = {initial: None}  # estado -> (estado anterior, nombre del operador)
    if initial & goals == goals:
        return result('ok', [], parent)
    frontier = deque([initial])
    while frontier:
        if stats['expanded'] % check_every == 0 and time.perf_counter() - start > time_limit:
            return result('timeout', None, parent)
        state = frontier.popleft()
        stats['expanded'] += 1
        candidates = list(always)
        rest = state
        while rest:  # recorrer los bits encendidos del estado
            low = rest & -rest
            candidates.extend(by_bit.get(low, ()))
            rest ^= low
        for name, pre, add, delete in candidates:
            if state & pre != pre:
                continue
            child = (state & ~delete) | add
            if child in parent:
                continue
            parent[child] = (state, name)
            stats['generated'] += 1
            if child & goals == goals:  # meta al generar: válido porque cada acción cuesta 1
                plan, node = [], child
                while parent[node] is not None:
                    node, op_name = parent[node]
                    plan.append(op_name)
                return result('ok', plan[::-1], parent)
            frontier.append(child)
        stats['max_frontier'] = max(stats['max_frontier'], len(frontier))
    return result('no_plan', None, parent)


def solve(domain_file, problem_file, time_limit):
    """Lee, instancia y resuelve. El límite de tiempo incluye la instanciación.

    Devuelve un dict con status ('ok', 'no_plan', 'timeout' o 'error'),
    plan en el formato JSON compartido (o None), tiempos y estadísticas.
    También sirve para el híbrido, con el problema PDDL que escribe el LLM.
    """
    start = time.perf_counter()
    try:
        task = ground_task(domain_file, problem_file)
    except ImportError:
        raise  # falta pyperplan: es un problema del entorno, no de la instancia
    except Exception as exc:  # PDDL mal formado: falla detectable
        return {'status': 'error', 'error': f'{type(exc).__name__}: {exc}', 'plan': None,
                'ground_seconds': time.perf_counter() - start,
                'elapsed_seconds': time.perf_counter() - start}
    ground_seconds = time.perf_counter() - start
    out = bfs(task, max(0.0, time_limit - ground_seconds))
    names = out.pop('plan')
    plan = None
    error = None
    if names is not None:
        try:
            plan = plan_from_pddl(names)
        except ValueError as exc:
            out['status'], error = 'error', str(exc)
    return {**out, 'error': error, 'plan': plan,
            'plan_length': len(plan['actions']) if plan else None,
            'ground_seconds': ground_seconds,
            'elapsed_seconds': time.perf_counter() - start}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('instances', type=Path)
    parser.add_argument('--output', type=Path, required=True, help='JSONL nuevo (no sobrescribe)')
    parser.add_argument('--pddl-dir', type=Path, default=ROOT / 'data' / 'pddl')
    parser.add_argument('--domain', type=Path, default=DEFAULT_DOMAIN)
    parser.add_argument('--time-limit', type=float, default=120.0, help='segundos por instancia')
    parser.add_argument('--seeds', type=int, nargs='+', default=[1, 2, 3],
                        help='BFS es determinista; las repeticiones miden la variación del tiempo')
    parser.add_argument('--levels', type=int, nargs='+', help='solo estos niveles (para el piloto)')
    args = parser.parse_args(argv)

    instances = json.loads(args.instances.read_text(encoding='utf-8'))
    if args.levels:
        instances = [i for i in instances if i['level'] in args.levels]
    if not instances:
        parser.error('no hay instancias que correr')
    machine = {'platform': platform.platform(), 'processor': platform.processor(),
               'python': platform.python_version()}
    counts = {}
    with args.output.open('x', encoding='utf-8', newline='\n') as output:
        for seed in args.seeds:
            for inst in instances:
                problem = args.pddl_dir / f'{inst["id"]}.pddl'
                res = solve(args.domain, problem, args.time_limit)
                row = {'instance_id': inst['id'], 'arm': 'classical', 'seed': seed,
                       'level': inst['level'], 'time_limit': args.time_limit,
                       'machine': machine, **res}
                output.write(json.dumps(row, ensure_ascii=False) + '\n')
                output.flush()
                counts[res['status']] = counts.get(res['status'], 0) + 1
                print(f"{inst['id']} semilla {seed}: {res['status']}, "
                      f"plan {res.get('plan_length')}, {res['elapsed_seconds']:.2f} s, "
                      f"{res.get('expanded')} expandidos", flush=True)
    print('resumen:', counts)


if __name__ == '__main__':
    main()
