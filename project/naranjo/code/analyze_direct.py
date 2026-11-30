#!/usr/bin/env python3
"""Summarize evaluated direct-arm JSONL. See DIRECT_ANALYSIS.md."""
import argparse
import csv
import json
import math
import statistics
from collections import Counter, defaultdict
from pathlib import Path


def wilson(successes, total):
    if not total:
        return None, None
    z = 1.959963984540054
    p = successes / total
    d = 1 + z * z / total
    center = (p + z * z / (2 * total)) / d
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / d
    return (0.0 if successes == 0 else max(0.0, center - half),
            1.0 if successes == total else min(1.0, center + half))


def analyze(instances, rows):
    levels = {}
    for item in instances:
        identifier, level = item['id'], item['level']
        if not isinstance(identifier, str) or identifier in levels or type(level) is not int:
            raise ValueError('instance ids must be unique strings and levels integers')
        levels[identifier] = level
    if not levels or not rows:
        raise ValueError('dataset and evaluated records must not be empty')
    seen, seeds = set(), set()
    grouped = defaultdict(list)
    for row in rows:
        identifier, seed = row['instance_id'], row['seed']
        if identifier not in levels or row['level'] != levels[identifier] or type(seed) is not int:
            raise ValueError('unknown instance, mismatched level, or invalid seed')
        key = identifier, seed
        if key in seen:
            raise ValueError('duplicate instance/seed')
        seen.add(key)
        seeds.add(seed)
        if type(row['valid']) is not bool:
            raise ValueError('valid must be boolean')
        category = row['failure_category']
        if (row['valid'] and category is not None) or (not row['valid'] and (not isinstance(category, str) or not category)):
            raise ValueError('failure_category must be null for success and nonempty for failure')
        grouped[(row['level'], seed)].append(row)
        grouped[('overall', seed)].append(row)
    expected = {(identifier, seed) for identifier in levels for seed in seeds}
    if seen != expected:
        raise ValueError(f'incomplete instance/seed matrix: {len(expected - seen)} missing')
    summary = []
    for (level, seed), group in sorted(grouped.items(), key=lambda x: (str(x[0][0]), x[0][1])):
        n = len(group)
        successes = sum(row['valid'] for row in group)
        low, high = wilson(successes, n)
        times = []
        for row in group:
            seconds = row.get('generation_seconds')
            if not row.get('cached', False) and seconds is not None:
                if isinstance(seconds, bool) or not isinstance(seconds, (int, float)) or not math.isfinite(seconds) or seconds < 0:
                    raise ValueError('invalid generation_seconds')
                times.append(seconds)
        failures = dict(sorted(Counter(row['failure_category'] for row in group if not row['valid']).items()))
        summary.append({'level': level, 'seed': seed, 'instances': n, 'valid': successes,
                        'fraction_valid': successes / n, 'wilson_95_low': low, 'wilson_95_high': high,
                        'failures': n - successes, 'failure_categories': failures,
                        'fresh_generation_time_n': len(times),
                        'fresh_generation_seconds_mean': statistics.mean(times) if times else None,
                        'fresh_generation_seconds_median': statistics.median(times) if times else None})
    return summary


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('dataset', type=Path)
    p.add_argument('evaluated_jsonl', type=Path)
    p.add_argument('output_prefix', type=Path, help='writes PREFIX.json and PREFIX.csv without overwriting')
    args = p.parse_args(argv)
    with args.dataset.open(encoding='utf-8') as f:
        instances = json.load(f)
    with args.evaluated_jsonl.open(encoding='utf-8') as f:
        rows = []
        for line in f:
            if not line.endswith('\n'):
                raise ValueError('incomplete final JSONL line')
            rows.append(json.loads(line))
    summary = analyze(instances, rows)
    json_path = Path(str(args.output_prefix) + '.json')
    csv_path = Path(str(args.output_prefix) + '.csv')
    if json_path.exists() or csv_path.exists():
        raise FileExistsError('output already exists')
    metadata = {'method': 'per-seed Wilson 95% interval over instances',
                'timing': 'fresh generation_seconds only; missing values excluded',
                'failure_denominator': 'all instance-seed records in group', 'summary': summary}
    with json_path.open('x', encoding='utf-8') as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)
        f.write('\n')
    with csv_path.open('x', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(summary[0]))
        writer.writeheader()
        for row in summary:
            writer.writerow({**row, 'failure_categories': json.dumps(row['failure_categories'], sort_keys=True)})


if __name__ == '__main__':
    main()
