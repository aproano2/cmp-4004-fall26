#!/usr/bin/env python3
"""Classical variant: our PDDL encoding solved by pyperplan 2.1.

Configurations used in the project:
  --search astar --heuristic lmcut   optimal (LM-cut is admissible), fewer expansions than BFS
  --search gbf   --heuristic hff     greedy best-first, fast but no optimality guarantee
Each search runs in a separate process so the time limit can stop it. Plans are
translated back to the shared JSON format and must be checked with evaluate_direct.py.
"""
import argparse
import json
import logging
import multiprocessing
import queue as queue_module
import re
import tempfile
import time
from pathlib import Path

from pddl import DOMAIN_PATH, op_to_action, to_problem

EXPANDED = re.compile(r'(\d+) Nodes expanded')


class _ExpansionCounter(logging.Handler):
    def __init__(self):
        super().__init__(logging.INFO)
        self.expanded = None

    def emit(self, record):
        match = EXPANDED.search(record.getMessage())
        if match:
            self.expanded = int(match.group(1))


def solve(problem_text, search, heuristic, domain_path=DOMAIN_PATH):
    """Run pyperplan in this process. Returns status, plan and statistics."""
    from pyperplan import planner  # imported here so the module loads without pyperplan
    counter = _ExpansionCounter()
    root = logging.getLogger()
    root.addHandler(counter)
    previous_level = root.level
    root.setLevel(logging.INFO)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            problem_path = Path(tmp) / 'problem.pddl'
            problem_path.write_text(problem_text, encoding='utf-8')
            began = time.perf_counter()
            task = planner._ground(planner._parse(str(domain_path), str(problem_path)))
            heuristic_obj = planner.HEURISTICS[heuristic](task) if heuristic else None
            grounded = time.perf_counter()
            solution = planner._search(task, planner.SEARCHES[search], heuristic_obj)
            finished = time.perf_counter()
    finally:
        root.removeHandler(counter)
        root.setLevel(previous_level)
    stats = {'expanded': counter.expanded, 'operators': len(task.operators),
             'ground_seconds': grounded - began, 'search_seconds': finished - grounded,
             'total_seconds': finished - began}
    if solution is None:
        return {'status': 'unsolvable', 'plan': None, 'plan_length': None, **stats}
    actions = [op_to_action(op.name) for op in solution]
    return {'status': 'ok', 'plan': {'actions': actions}, 'plan_length': len(actions), **stats}


def _worker(queue, problem_text, search, heuristic):
    try:
        queue.put(solve(problem_text, search, heuristic))
    except Exception as exc:  # reported as a row, never silently dropped
        queue.put({'status': 'error', 'error': f'{type(exc).__name__}: {exc}', 'plan': None})


def solve_with_limit(problem_text, search, heuristic, time_limit):
    queue = multiprocessing.Queue()
    process = multiprocessing.Process(target=_worker, args=(queue, problem_text, search, heuristic))
    began = time.perf_counter()
    process.start()
    # Read before join: a child blocked writing to the queue would never exit.
    try:
        result = queue.get(timeout=time_limit)
    except queue_module.Empty:
        process.terminate()
        result = {'status': 'limit', 'plan': None, 'plan_length': None, 'expanded': None,
                  'total_seconds': time.perf_counter() - began}
    process.join()
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='Example: python code/pyperplan_arm.py data/direct-eval.json --output results/pyperplan-astar-lmcut.jsonl --search astar --heuristic lmcut')
    parser.add_argument('instances', type=Path)
    parser.add_argument('--output', type=Path, required=True, help='new JSONL file (will not overwrite)')
    parser.add_argument('--search', default='astar', help='pyperplan search, e.g. astar, gbf, bfs')
    parser.add_argument('--heuristic', default='lmcut', help='pyperplan heuristic, e.g. lmcut, hff, hmax; "none" for blind searches')
    parser.add_argument('--repeats', type=int, default=3, help='deterministic; repeats only measure timing noise (stored as "seed")')
    parser.add_argument('--time-limit', type=float, default=60.0, help='seconds per run, including parsing and grounding')
    args = parser.parse_args(argv)
    heuristic = None if args.heuristic == 'none' else args.heuristic
    from pyperplan import planner
    if args.search not in planner.SEARCHES or (heuristic and heuristic not in planner.HEURISTICS):
        parser.error(f'search must be one of {sorted(planner.SEARCHES)}, heuristic one of {sorted(planner.HEURISTICS)}')
    instances = json.loads(args.instances.read_text(encoding='utf-8'))
    if isinstance(instances, dict):
        instances = [instances]
    config = f'{args.search}-{heuristic or "none"}'
    with args.output.open('x', encoding='utf-8') as output:
        for instance in instances:
            problem_text = to_problem(instance, name=instance['id'])
            for repeat in range(1, args.repeats + 1):
                result = solve_with_limit(problem_text, args.search, heuristic, args.time_limit)
                row = {'arm': 'classical-pyperplan', 'planner': config, 'pyperplan_version': '2.1',
                       'instance_id': instance['id'], 'level': instance.get('level'), 'seed': repeat,
                       'time_limit': args.time_limit, **result,
                       'cached': False, 'generation_seconds': result.get('total_seconds')}
                output.write(json.dumps(row, ensure_ascii=False) + '\n')
                output.flush()
            print(f"{instance['id']} {config}: {result['status']} length={result.get('plan_length')} "
                  f"expanded={result.get('expanded')} {result.get('total_seconds', 0):.3f}s", flush=True)


if __name__ == '__main__':
    main()
