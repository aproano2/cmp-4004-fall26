#!/usr/bin/env python3
"""Independently simulate direct plans and annotate the original JSONL rows."""
import argparse
import json
from pathlib import Path


def evaluate_plan(instance, plan):
    """Return (category, detail, zero-based action index); category None means valid."""
    if not isinstance(plan, dict) or not isinstance(plan.get('actions'), list):
        return 'malformed_plan', 'expected an object with an actions array', None
    trucks = dict(instance['trucks'])
    packages = {name: ('location', item['origin']) for name, item in instance['packages'].items()}
    roads = {frozenset(edge) for edge in instance['roads']}
    for index, action in enumerate(plan['actions']):
        def fail(category, detail):
            return category, detail, index
        if not isinstance(action, dict):
            return fail('malformed_action', 'action must be an object')
        kind = action.get('action')
        keys = {'drive': {'action', 'truck', 'from', 'to'},
                'load': {'action', 'truck', 'package', 'location'},
                'unload': {'action', 'truck', 'package', 'location'}}
        if not isinstance(kind, str) or kind not in keys or set(action) != keys[kind] or not all(isinstance(v, str) for v in action.values()):
            return fail('malformed_action', 'unknown action or incorrect fields')
        truck = action['truck']
        if truck not in trucks:
            return fail('unknown_entity', 'unknown truck')
        if kind == 'drive':
            source, destination = action['from'], action['to']
            if source not in instance['locations'] or destination not in instance['locations']:
                return fail('unknown_entity', 'unknown location')
            if trucks[truck] != source:
                return fail('drive_wrong_location', 'truck is not at the source')
            if source == destination or frozenset((source, destination)) not in roads:
                return fail('drive_no_road', 'no road between source and destination')
            trucks[truck] = destination
        else:
            package, location = action['package'], action['location']
            if package not in packages or location not in instance['locations']:
                return fail('unknown_entity', 'unknown package or location')
            if trucks[truck] != location:
                return fail(kind + '_truck_location', 'truck is not at location')
            if kind == 'load':
                if packages[package] != ('location', location):
                    return fail('load_package_location', 'package is not outside a truck at location')
                if sum(value == ('truck', truck) for value in packages.values()) >= instance['capacity']:
                    return fail('load_capacity', 'truck has no free capacity')
                packages[package] = ('truck', truck)
            else:
                if packages[package] != ('truck', truck):
                    return fail('unload_package_location', 'package is not in truck')
                packages[package] = ('location', location)
    missing = [name for name, item in instance['packages'].items()
               if packages[name] != ('location', item['destination'])]
    if missing:
        return 'goal_not_met', 'undelivered packages: ' + ', '.join(missing), None
    return None, None, None


def evaluate_row(instance, row):
    status = row.get('status')
    if status != 'ok':
        category = status if isinstance(status, str) and status else 'missing_status'
        detail, index = row.get('error'), None
    else:
        category, detail, index = evaluate_plan(instance, row.get('plan'))
    return {**row, 'level': instance.get('level'), 'valid': category is None,
            'failure_category': category, 'failure_detail': detail, 'failed_action_index': index}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('instances', type=Path)
    parser.add_argument('results', type=Path)
    parser.add_argument('output', type=Path, help='new JSONL file (will not overwrite)')
    args = parser.parse_args()
    instances = json.loads(args.instances.read_text(encoding='utf-8'))
    if isinstance(instances, dict):
        instances = [instances]
    by_id = {item['id']: item for item in instances}
    if len(by_id) != len(instances):
        parser.error('duplicate instance IDs')
    rows, seen = [], set()
    with args.results.open(encoding='utf-8') as source:
        for number, line in enumerate(source, 1):
            if not line.endswith('\n'):
                parser.error(f'incomplete line {number}')
            row = json.loads(line)
            key = (row['instance_id'], row['seed'])
            if key in seen or key[0] not in by_id:
                parser.error(f'duplicate key or unknown instance at line {number}')
            seen.add(key)
            rows.append(evaluate_row(by_id[key[0]], row))
    with args.output.open('x', encoding='utf-8') as output:
        for row in rows:
            output.write(json.dumps(row, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    main()
