#!/usr/bin/env python3
"""Tabla de escalado del enfoque clásico por nivel: tiempo, estados y largo del plan.

Lee el JSONL evaluado de classical_pddl.py. Para cada instancia promedia el
tiempo de sus semillas (BFS es determinista: estados y plan no cambian entre
semillas; solo varía el tiempo). Luego resume por nivel sobre las instancias:
mediana, percentil 95, máximo y media con un intervalo bootstrap del 95 %
(10 000 remuestreos de instancias, semilla fija, así que el resultado es
reproducible). También informa la variación del tiempo entre semillas.

Uso, desde project/naranjo/:
    python code/classical_scaling.py results/classical-pddl-evaluated.jsonl results/classical-pddl-scaling
Escribe results/classical-pddl-scaling.json y .csv (no sobrescribe).
"""
import argparse
import csv
import json
import math
import random
import statistics
from pathlib import Path

METRICS = ('elapsed_seconds', 'expanded', 'plan_length')
BOOTSTRAP = 10_000


def percentile(values, q):
    """Percentil con interpolación lineal (como numpy por defecto)."""
    data = sorted(values)
    position = (len(data) - 1) * q
    low, high = math.floor(position), math.ceil(position)
    return data[low] + (data[high] - data[low]) * (position - low)


def bootstrap_mean_ci(values, seed, reps=BOOTSTRAP):
    rng = random.Random(seed)
    n = len(values)
    means = sorted(sum(rng.choice(values) for _ in range(n)) / n for _ in range(reps))
    return percentile(means, 0.025), percentile(means, 0.975)


def per_instance(rows):
    """{(level, instance): {métrica: media sobre semillas}} y variación del tiempo entre semillas."""
    groups = {}
    for row in rows:
        if row.get('status') != 'ok' or not row.get('valid'):
            raise ValueError(f"{row['instance_id']} semilla {row['seed']}: "
                             f"status={row.get('status')} valid={row.get('valid')}")
        groups.setdefault((row['level'], row['instance_id']), []).append(row)
    out, spreads = {}, []
    for key, group in groups.items():
        for metric in ('expanded', 'plan_length'):
            if len({r[metric] for r in group}) != 1:
                raise ValueError(f'{key[1]}: {metric} cambia entre semillas')
        times = [r['elapsed_seconds'] for r in group]
        out[key] = {m: statistics.fmean(r[m] for r in group) for m in METRICS}
        out[key]['seeds'] = len(group)
        if len(times) > 1 and statistics.fmean(times) > 0:
            spreads.append(statistics.stdev(times) / statistics.fmean(times))
    return out, spreads


def summarize(rows):
    instances, spreads = per_instance(rows)
    levels = sorted({level for level, _ in instances})
    table = []
    for level in levels:
        items = [v for (lv, _), v in sorted(instances.items()) if lv == level]
        entry = {'level': level, 'instances': len(items),
                 'seeds_per_instance': sorted({v['seeds'] for v in items})}
        for metric in METRICS:
            values = [v[metric] for v in items]
            low, high = bootstrap_mean_ci(values, seed=f'{level}-{metric}')
            entry[metric] = {'median': statistics.median(values), 'p95': percentile(values, 0.95),
                             'min': min(values), 'max': max(values),
                             'mean': statistics.fmean(values), 'mean_ci95_low': low,
                             'mean_ci95_high': high}
        table.append(entry)
    max_row = max(rows, key=lambda r: r['elapsed_seconds'])
    return {'levels': table,
            'slowest_run': {k: max_row[k] for k in ('instance_id', 'seed', 'elapsed_seconds')},
            'time_cv_between_seeds_median': statistics.median(spreads) if spreads else None,
            'note': 'Estadísticos sobre instancias; el tiempo de cada instancia es la media de sus '
                    'semillas. IC del 95 % por bootstrap de la media (10 000 remuestreos).'}


def write_outputs(summary, prefix):
    json_path, csv_path = Path(f'{prefix}.json'), Path(f'{prefix}.csv')
    for path in (json_path, csv_path):
        if path.exists():
            raise FileExistsError(path)
    json_path.write_bytes((json.dumps(summary, indent=2) + '\n').encode('utf-8'))
    with csv_path.open('x', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['level', 'instances', 'metric', 'median', 'p95', 'min', 'max',
                         'mean', 'mean_ci95_low', 'mean_ci95_high'])
        for entry in summary['levels']:
            for metric in METRICS:
                s = entry[metric]
                writer.writerow([entry['level'], entry['instances'], metric, s['median'], s['p95'],
                                 s['min'], s['max'], s['mean'], s['mean_ci95_low'],
                                 s['mean_ci95_high']])
    return json_path, csv_path


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('evaluated', type=Path)
    parser.add_argument('prefix', help='ruta de salida sin extensión')
    args = parser.parse_args(argv)
    rows = [json.loads(line) for line in args.evaluated.read_text(encoding='utf-8').splitlines()]
    summary = summarize(rows)
    write_outputs(summary, args.prefix)
    print(f"{'nivel':>5} {'tiempo mediana':>15} {'p95':>8} {'máx':>8} {'estados mediana':>16} {'plan mediana':>13}")
    for e in summary['levels']:
        t, x, p = e['elapsed_seconds'], e['expanded'], e['plan_length']
        print(f"{e['level']:>5} {t['median']:>13.2f} s {t['p95']:>6.2f} s {t['max']:>6.2f} s "
              f"{x['median']:>16,.0f} {p['median']:>13.1f}")
    print(f"variación del tiempo entre semillas (CV mediano): "
          f"{summary['time_cv_between_seeds_median']:.1%}")


if __name__ == '__main__':
    main()
