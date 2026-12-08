#!/usr/bin/env python3
"""Compare official evaluated runs; writes new scorecards and PNG figures."""
import argparse
import csv
import hashlib
import json
import math
import random
import statistics
from collections import Counter
from pathlib import Path


def load_jsonl(path):
    with path.open(encoding='utf-8') as source:
        lines = list(source)
    if any(not line.endswith('\n') for line in lines):
        raise ValueError(f'incomplete line in {path}')
    return [json.loads(line) for line in lines]


def validate(dataset, direct, classical, hybrid, raw_direct, raw_classical, raw_hybrid, reference):
    instances = {row['id']: row for row in dataset}
    if len(instances) != len(dataset) or set(reference) != set(instances):
        raise ValueError('duplicate IDs or reference set mismatch')
    expected = {(key, seed) for key in instances for seed in (1, 2, 3)}
    def index(rows, raw, arm):
        result = {}
        for row in rows:
            key = (row['instance_id'], row['seed'])
            if key not in expected or key in result or row['level'] != instances[key[0]]['level']:
                raise ValueError(f'invalid {arm} key or level: {key}')
            if type(row['valid']) is not bool or row.get('arm') != arm:
                raise ValueError(f'invalid {arm} verdict or arm')
            if row['valid'] != (row['failure_category'] is None):
                raise ValueError(f'inconsistent {arm} failure category')
            result[key] = row
        original = {(row['instance_id'], row['seed']): row for row in raw}
        if set(result) != expected or len(raw) != len(expected) or set(original) != expected:
            raise ValueError(f'incomplete {arm} results')
        for key, row in result.items():
            if any(row.get(field) != value for field, value in original[key].items()):
                raise ValueError(f'evaluated row does not preserve original {arm} fields: {key}')
        return result
    for key, ref in reference.items():
        if ref['level'] != instances[key]['level'] or ref['optimal_length'] != len(ref['plan']['actions']):
            raise ValueError(f'invalid reference {key}')
    return instances, index(direct, raw_direct, 'direct'), index(classical, raw_classical, 'classical'), index(hybrid, raw_hybrid, 'hybrid')


def mean_ci(values, rng, repetitions=5000):
    """Percentile bootstrap over instances, with repeated seed values pre-averaged."""
    n = len(values)
    estimates = sorted(sum(rng.choice(values) for _ in range(n)) / n for _ in range(repetitions))
    return statistics.mean(values), estimates[int(repetitions * .025)], estimates[int(repetitions * .975)]


def summarize(instances, direct, classical, hybrid):
    rng = random.Random(4004)
    groups = [('overall', sorted(instances))] + [(level, sorted(k for k, v in instances.items() if v['level'] == level)) for level in sorted({v['level'] for v in instances.values()})]
    result = []
    for level, ids in groups:
        arms = {name: [statistics.mean(rows[(i, s)]['valid'] for s in (1, 2, 3)) for i in ids]
                for name, rows in [('direct', direct), ('classical', classical), ('hybrid', hybrid)]}
        comparisons = [(name, vals) for name, vals in arms.items()]
        for left, right in [('direct', 'classical'), ('hybrid', 'classical'), ('hybrid', 'direct')]:
            comparisons.append((f'{left}_minus_{right}', [x - y for x, y in zip(arms[left], arms[right])]))
        for name, vals in comparisons:
            mean, low, high = mean_ci(vals, rng)
            result.append({'level': level, 'metric': name, 'instances': len(ids), 'mean': mean, 'ci_low': low, 'ci_high': high})
    return result


def plot(instances, direct, classical, hybrid, reference, summary, out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    levels = sorted({v['level'] for v in instances.values()})
    ids = {level: [i for i, v in instances.items() if v['level'] == level] for level in levels}
    def save(name):
        plt.tight_layout()
        plt.savefig(out / name, dpi=150)
        plt.close()
    plt.figure(figsize=(8, 5))
    for arm, color in [('direct', '#0072b2'), ('classical', '#d55e00'), ('hybrid', '#009e73')]:
        data = [next(r for r in summary if r['level'] == level and r['metric'] == arm) for level in levels]
        means = [r['mean'] for r in data]
        plt.errorbar(levels, means, yerr=[[m-r['ci_low'] for m,r in zip(means,data)], [r['ci_high']-m for m,r in zip(means,data)]], marker='o', capsize=4, label=arm, color=color)
    plt.xlabel('Nivel'); plt.ylabel('Fracción válida'); plt.ylim(-.04, 1.04); plt.xticks(levels); plt.legend(); plt.title('Validez por nivel: IC bootstrap 95 % por instancia')
    plt.figtext(.5, .01, 'n=25 instancias por nivel; tres semillas por instancia. IC nulo no implica certeza.', ha='center', fontsize=9); save('01-validity.png')
    plt.figure(figsize=(8, 5)); plt.axhline(0, color='black', linewidth=1)
    for metric, color in [('direct_minus_classical', '#0072b2'), ('hybrid_minus_classical', '#009e73'), ('hybrid_minus_direct', '#cc79a7')]:
        data = [next(r for r in summary if r['level'] == level and r['metric'] == metric) for level in levels]
        means = [r['mean'] for r in data]
        plt.errorbar(levels, means, yerr=[[m-r['ci_low'] for m,r in zip(means,data)], [r['ci_high']-m for m,r in zip(means,data)]], fmt='o-', capsize=4, label=metric, color=color)
    plt.xlabel('Nivel'); plt.ylabel('Diferencia de fracción válida'); plt.xticks(levels); plt.legend(); plt.title('Diferencias pareadas: IC bootstrap 95 % por instancia')
    plt.figtext(.5, .01, 'n=25 instancias por nivel; tres semillas por instancia. IC nulo no implica certeza.', ha='center', fontsize=9); save('02-paired-difference.png')
    cats = sorted({r['failure_category'] or 'válido' for r in direct.values()})
    plt.figure(figsize=(12, 6))
    for cat in cats:
        points = [(pos, seed + 3 * index) for index, level in enumerate(levels)
                  for pos, i in enumerate(sorted(ids[level])) for seed in (1, 2, 3)
                  if (direct[(i, seed)]['failure_category'] or 'válido') == cat]
        plt.scatter([p[0] for p in points], [p[1] for p in points], s=18, label=cat)
    plt.xlabel('Índice de instancia dentro del nivel'); plt.ylabel('Nivel / semilla')
    plt.yticks([2 + 3*i for i in range(len(levels))], [str(l) for l in levels]); plt.title('Resultado directo: tres filas por nivel, una por semilla')
    plt.legend(fontsize=7, loc='upper left', bbox_to_anchor=(1, 1)); save('03-direct-failures.png')
    plt.figure(figsize=(9, 5))
    jitter = random.Random(4004)
    for arm, rows, field, color, offset in [('directo', direct, 'generation_seconds', '#0072b2', -.2), ('clásico', classical, 'elapsed_seconds', '#d55e00', 0), ('híbrido', hybrid, 'elapsed_seconds', '#009e73', .2)]:
        xx, yy = [], []
        for level in levels:
            for i in ids[level]:
                for s in (1, 2, 3):
                    row = rows[(i, s)]; t = row.get(field)
                    if not row.get('cached', False) and isinstance(t, (int, float)) and not isinstance(t, bool) and math.isfinite(t) and t > 0:
                        xx.append(level + offset + jitter.uniform(-.09, .09)); yy.append(t)
        plt.scatter(xx, yy, s=10, alpha=.4, label=f'{arm} (n={len(yy)})', color=color)
    plt.yscale('log'); plt.xlabel('Nivel'); plt.ylabel('Segundos por ejecución (escala log)'); plt.xticks(levels); plt.legend(); plt.title('Tiempos: medidas distintas; sin comparabilidad directa'); save('04-timing.png')
    plt.figure(figsize=(9, 5))
    for label, rows, color, offset in [('directo válido', direct, '#0072b2', -.2), ('clásico válido', classical, '#d55e00', 0), ('híbrido válido', hybrid, '#009e73', .2)]:
        xx, yy = [], []
        for level in levels:
            for i in ids[level]:
                for s in (1, 2, 3):
                    if rows[(i, s)]['valid'] and reference[i]['optimal_length'] > 0:
                        xx.append(level + offset + jitter.uniform(-.09, .09))
                        yy.append(len(rows[(i,s)]['plan']['actions']) / reference[i]['optimal_length'])
        plt.scatter(xx, yy, s=12, alpha=.5, label=f'{label} (n={len(yy)})', color=color)
    plt.axhline(1, color='black', linewidth=1, linestyle='--'); plt.xlabel('Nivel'); plt.ylabel('Longitud / longitud óptima'); plt.xticks(levels); plt.legend(); plt.title('Calidad solo entre planes válidos (una ejecución por punto)'); save('05-plan-length.png')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=Path(__file__).resolve().parent.parent)
    p.add_argument('--output', type=Path, required=True, help='new output directory')
    p.add_argument('--figures', type=Path, required=True, help='new figure directory under fig')
    args = p.parse_args(); root = args.root
    paths = [root / p for p in ['data/instances.json', 'data/reference_plans.json', 'results/direct-final-evaluated.jsonl', 'results/classical-pddl-evaluated.jsonl', 'results/hybrid-evaluated.jsonl', 'results/direct-final.jsonl', 'results/classical-pddl.jsonl', 'results/hybrid.jsonl']]
    dataset, reference = [json.loads(p.read_text(encoding='utf-8')) for p in paths[:2]]
    direct, classical, hybrid, raw_direct, raw_classical, raw_hybrid = [load_jsonl(p) for p in paths[2:]]
    instances, direct, classical, hybrid = validate(dataset, direct, classical, hybrid, raw_direct, raw_classical, raw_hybrid, reference)
    summary = summarize(instances, direct, classical, hybrid)
    if args.output.exists() or args.figures.exists():
        raise FileExistsError('output and figure directories must not exist')
    args.output.mkdir(parents=False, exist_ok=False)
    args.figures.mkdir(parents=False, exist_ok=False)
    payload = {'method': 'Mean over seeds within each instance; paired percentile bootstrap over instances, 5000 replicates, seed 4004. Fixed constructed benchmark; intervals are descriptive and do not establish population generalization. Identical observed values produce zero-width intervals, not certainty.', 'timing': 'Direct generation time, classical elapsed time and hybrid elapsed time include different work; descriptive only. Cached runs are excluded.', 'quality': 'Plan-length ratios condition on successful plans and are not an unconditional comparison.', 'inputs_sha256': {str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}, 'summary': summary}
    (args.output / 'scorecard.json').write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    with (args.output / 'scorecard.csv').open('x', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(summary[0]), lineterminator='\n'); writer.writeheader(); writer.writerows(summary)
    plot(instances, direct, classical, hybrid, reference, summary, args.figures)


if __name__ == '__main__':
    main()
