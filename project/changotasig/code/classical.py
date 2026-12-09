#!/usr/bin/env python3
"""Classical arm: breadth-first search over the logistics state space.

Guarantee: every action costs one step, so BFS returns a plan with the fewest
possible actions whenever one exists (complete and optimal), and reports
"unsolvable" after exhausting the reachable state space. This holds only if the
search finishes within the expansion and time limits; otherwise the row has
status "limit" and no plan.
"""
import argparse
import json
import time
from collections import deque
from pathlib import Path


def compile_instance(instance):
    """Map names to integers. Package position < L is a location; L + i is truck i."""
    locations = list(instance['locations'])
    trucks = sorted(instance['trucks'])
    packages = sorted(instance['packages'])
    loc = {name: i for i, name in enumerate(locations)}
    neighbours = [set() for _ in locations]
    for a, b in instance['roads']:
        if a != b:
            neighbours[loc[a]].add(loc[b])
            neighbours[loc[b]].add(loc[a])
    start = (tuple(loc[instance['trucks'][t]] for t in trucks),
             tuple(loc[instance['packages'][p]['origin']] for p in packages))
    goal = tuple(loc[instance['packages'][p]['destination']] for p in packages)
    return {'locations': locations, 'trucks': trucks, 'packages': packages,
            'neighbours': [sorted(n) for n in neighbours], 'start': start, 'goal': goal,
            'capacity': instance['capacity']}


def successors(problem, state):
    """Yield (action tuple, next state) in a fixed order: unload, load, drive per truck."""
    truck_locs, pkg_pos = state
    n_locs = len(problem['locations'])
    for ti, here in enumerate(truck_locs):
        in_truck = n_locs + ti
        carried = [pi for pi, pos in enumerate(pkg_pos) if pos == in_truck]
        for pi in carried:
            new = list(pkg_pos)
            new[pi] = here
            yield ('unload', ti, pi, here), (truck_locs, tuple(new))
        if len(carried) < problem['capacity']:
            for pi, pos in enumerate(pkg_pos):
                if pos == here:
                    new = list(pkg_pos)
                    new[pi] = in_truck
                    yield ('load', ti, pi, here), (truck_locs, tuple(new))
        for there in problem['neighbours'][here]:
            new_trucks = list(truck_locs)
            new_trucks[ti] = there
            yield ('drive', ti, here, there), (tuple(new_trucks), pkg_pos)


def to_json_action(problem, step):
    kind, ti, a, b = step
    truck, names = problem['trucks'][ti], problem['locations']
    if kind == 'drive':
        return {'action': 'drive', 'truck': truck, 'from': names[a], 'to': names[b]}
    return {'action': kind, 'truck': truck, 'package': problem['packages'][a], 'location': names[b]}


def bfs(instance, *, max_expansions=None, time_limit=None):
    """Return a dict with status ('ok', 'unsolvable' or 'limit'), plan and search statistics."""
    problem = compile_instance(instance)
    began = time.perf_counter()
    start, goal = problem['start'], problem['goal']
    parent = {start: None}
    frontier = deque([start])
    expanded = 0
    found = start if start[1] == goal else None
    while frontier and found is None:
        if max_expansions is not None and expanded >= max_expansions:
            break
        if time_limit is not None and time.perf_counter() - began > time_limit:
            break
        state = frontier.popleft()
        expanded += 1
        for step, nxt in successors(problem, state):
            if nxt in parent:
                continue
            parent[nxt] = (state, step)
            # Goal test on generation is still optimal for unit-cost BFS.
            if nxt[1] == goal:
                found = nxt
                break
            frontier.append(nxt)
    seconds = time.perf_counter() - began
    stats = {'expanded': expanded, 'generated': len(parent), 'search_seconds': seconds}
    if found is None:
        return {'status': 'limit' if frontier else 'unsolvable', 'plan': None,
                'plan_length': None, **stats}
    steps = []
    while parent[found] is not None:
        found, step = parent[found]
        steps.append(step)
    actions = [to_json_action(problem, s) for s in reversed(steps)]
    return {'status': 'ok', 'plan': {'actions': actions}, 'plan_length': len(actions), **stats}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='Example: python code/classical.py data/direct-eval.json --output results/classical-eval.jsonl --repeats 3')
    parser.add_argument('instances', type=Path, help='JSON instance object or array')
    parser.add_argument('--output', type=Path, required=True, help='new JSONL file (will not overwrite)')
    parser.add_argument('--repeats', type=int, default=3,
                        help='BFS is deterministic; repeats only measure timing noise (stored as "seed")')
    parser.add_argument('--max-expansions', type=int, default=5_000_000)
    parser.add_argument('--time-limit', type=float, default=60.0, help='seconds per search')
    parser.add_argument('--ground-truth', type=Path,
                        help='also write {instance id: optimal plan length} to this new JSON file')
    args = parser.parse_args(argv)
    instances = json.loads(args.instances.read_text(encoding='utf-8'))
    if isinstance(instances, dict):
        instances = [instances]
    ids = [i['id'] for i in instances]
    if len(set(ids)) != len(ids):
        parser.error('duplicate instance IDs')
    optimal = {}
    with args.output.open('x', encoding='utf-8') as output:
        for instance in instances:
            for repeat in range(1, args.repeats + 1):
                result = bfs(instance, max_expansions=args.max_expansions, time_limit=args.time_limit)
                row = {'arm': 'classical', 'instance_id': instance['id'], 'level': instance.get('level'),
                       'seed': repeat, 'algorithm': 'bfs', 'max_expansions': args.max_expansions,
                       'time_limit': args.time_limit, **result,
                       # Names shared with the direct arm so analyze_direct.py can summarise timing.
                       'cached': False, 'generation_seconds': result['search_seconds']}
                output.write(json.dumps(row, ensure_ascii=False) + '\n')
                output.flush()
            optimal[instance['id']] = result['plan_length']
            print(f"{instance['id']}: {result['status']} length={result['plan_length']} "
                  f"expanded={result['expanded']} {result['search_seconds']:.3f}s", flush=True)
    if args.ground_truth:
        with args.ground_truth.open('x', encoding='utf-8') as f:
            json.dump(optimal, f, indent=2)
            f.write('\n')


if __name__ == '__main__':
    main()
