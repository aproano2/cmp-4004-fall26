#!/usr/bin/env python3
"""Ablación, taxonomía de fallos y costos del enfoque híbrido.

Las variantes se reconstruyen a partir de los intentos registrados por hybrid.py,
sin nuevas llamadas al LLM. Las variantes de reparación y verificación usan las
mismas llamadas que el híbrido completo hasta el punto en que se separan:

  full                   LLM -> BFS -> verificador, con reparación (lo que se ejecutó).
  no_repair              Solo el primer intento: sin devolverle el error al LLM.
  no_verifier            Sin verificador: se acepta el primer plan que encuentre el BFS.
                         La reparación por PDDL ilegible o sin plan es la misma que en full,
                         porque no depende del verificador.
  no_verifier_no_repair  Primer intento, y se acepta cualquier plan del BFS.
  no_solver              Comparación con el enfoque directo oficial, no una ablación
                         aislada: cambian el prompt y el procedimiento.

Una respuesta "silenciosamente incorrecta" es un plan entregado como solución que el
verificador independiente rechaza: el usuario no tendría forma de notarlo.

Uso, desde project/naranjo/:
    python code/hybrid_ablation.py --output results/hybrid-analysis --figures fig
"""
import argparse
import csv
import hashlib
import json
import random
import statistics
from collections import Counter, defaultdict
from pathlib import Path

from analyze_direct import wilson
from compare_official import mean_ci
from evaluate_direct import evaluate_plan
from translation_diff import diff

ROOT = Path(__file__).resolve().parent.parent
SEEDS = (1, 2, 3)
REPAIRABLE = {'truncated', 'no_pddl', 'parse_error', 'no_plan'}  # no dependen del verificador
VARIANTS = ['full', 'no_repair', 'no_verifier', 'no_verifier_no_repair', 'no_solver']
LABELS = {'full': 'Híbrido completo', 'no_repair': 'Sin reparación', 'no_verifier': 'Sin verificador',
          'no_verifier_no_repair': 'Sin verificador ni reparación',
          'no_solver': 'LLM directo (comparación)', 'classical': 'Clásico (traducción exacta)'}
# Taxonomía en el formato del Duel Scorecard.
DUEL = {'accepted': 'correct', 'invalid_plan': 'caught: wrong model (refuses)',
        'no_plan': 'caught: unsolvable model (refuses)', 'parse_error': 'caught: malformed PDDL (refuses)',
        'no_pddl': 'caught: malformed output (refuses)', 'truncated': 'caught: malformed output (refuses)',
        'solver_timeout': 'times out', 'llm_timeout': 'times out', 'llm_error': 'error'}


def text_sha256(path):
    """Hash input bytes after normalizing CRLF to LF across checkouts."""
    return hashlib.sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest()


def load_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]


def plan_of(attempt):
    return (attempt.get('solver') or {}).get('plan')


def variant_answer(row, variant):
    """(status, plan) que habría devuelto esa variante. status 'ok' = entregó un plan."""
    attempts = row['attempts']
    if variant == 'full':
        return row['status'], row['plan']
    if variant == 'no_repair':
        first = attempts[0]
        return ('ok', plan_of(first)) if first['outcome'] == 'accepted' else (first['outcome'], None)
    chain = attempts if variant == 'no_verifier' else attempts[:1]
    for attempt in chain:
        if attempt['outcome'] in ('accepted', 'invalid_plan'):
            return 'ok', plan_of(attempt)
        if attempt['outcome'] not in REPAIRABLE:
            return attempt['outcome'], None
    return chain[-1]['outcome'], None


def derive(instances, hybrid_rows, direct_rows, classical_rows):
    """Filas por (variante, instancia, semilla) con answered, valid y silent_wrong."""
    out = []
    for row in hybrid_rows:
        inst = instances[row['instance_id']]
        for variant in VARIANTS[:-1]:
            status, plan = variant_answer(row, variant)
            answered = status == 'ok'
            category = evaluate_plan(inst, plan)[0] if answered else status
            out.append({'variant': variant, 'instance_id': row['instance_id'], 'seed': row['seed'],
                        'level': inst['level'], 'answered': answered, 'valid': answered and category is None,
                        'silent_wrong': answered and category is not None, 'failure_category': category})
    for name, rows in (('no_solver', direct_rows), ('classical', classical_rows)):
        for row in rows:
            answered = row.get('status') == 'ok'
            out.append({'variant': name, 'instance_id': row['instance_id'], 'seed': row['seed'],
                        'level': instances[row['instance_id']]['level'], 'answered': answered,
                        'valid': bool(row['valid']), 'silent_wrong': answered and not row['valid'],
                        'failure_category': row.get('failure_category')})
    return out


def check_complete(instances, rows, name):
    keys = Counter((r['instance_id'], r['seed']) for r in rows)
    expected = {(i, s) for i in instances for s in SEEDS}
    if set(keys) != expected or max(keys.values()) != 1:
        raise ValueError(f'{name}: faltan, sobran o se repiten pares instancia/semilla')


def ablation_tables(instances, derived):
    rng = random.Random(4004)
    by = {(r['variant'], r['instance_id'], r['seed']): r for r in derived}
    levels = sorted({v['level'] for v in instances.values()})
    groups = [('overall', sorted(instances))] + [(lv, sorted(i for i, v in instances.items() if v['level'] == lv)) for lv in levels]
    variants = VARIANTS + ['classical']
    boot, per_seed = [], []
    for level, ids in groups:
        means = {}
        for variant in variants:
            for metric in ('valid', 'answered', 'silent_wrong'):
                vals = [statistics.mean(by[(variant, i, s)][metric] for s in SEEDS) for i in ids]
                mean, low, high = mean_ci(vals, rng)
                means[(variant, metric)] = vals
                boot.append({'level': level, 'variant': variant, 'metric': metric, 'instances': len(ids),
                             'mean': mean, 'ci_low': low, 'ci_high': high})
            for seed in SEEDS:
                rows = [by[(variant, i, seed)] for i in ids]
                valid = sum(r['valid'] for r in rows)
                low, high = wilson(valid, len(rows))
                per_seed.append({'level': level, 'variant': variant, 'seed': seed, 'instances': len(rows),
                                 'answered': sum(r['answered'] for r in rows), 'valid': valid,
                                 'silent_wrong': sum(r['silent_wrong'] for r in rows),
                                 'wilson_95_low': low, 'wilson_95_high': high})
        # Lo que aporta cada componente: diferencia pareada por instancia.
        for removed, metric in (('no_repair', 'valid'), ('no_verifier', 'valid'),
                                ('no_verifier', 'silent_wrong'), ('no_solver', 'valid'),
                                ('no_solver', 'silent_wrong')):
            diffs = [a - b for a, b in zip(means[('full', metric)], means[(removed, metric)])]
            mean, low, high = mean_ci(diffs, rng)
            boot.append({'level': level, 'variant': f'full_minus_{removed}', 'metric': metric,
                         'instances': len(ids), 'mean': mean, 'ci_low': low, 'ci_high': high})
    return boot, per_seed


def failure_tables(instances, hybrid_rows):
    final, first, transitions, translation = Counter(), Counter(), Counter(), Counter()
    attempts_with_pddl = Counter()
    exact = Counter()
    benign = 0
    for row in hybrid_rows:
        level = row['level']
        final[(level, row['status'] if row['status'] != 'ok' else 'accepted')] += 1
        first[(level, row['attempts'][0]['outcome'])] += 1
        if len(row['attempts']) > 1:
            transitions[(row['attempts'][0]['outcome'], row['attempts'][1]['outcome'])] += 1
        for attempt in row['attempts']:
            if attempt.get('pddl') is None:
                continue
            found = diff(instances[row['instance_id']], attempt['pddl'])
            key = (level, attempt['attempt'])
            attempts_with_pddl[key] += 1
            exact[key] += not found
            for category in found:
                translation[(level, attempt['attempt'], category)] += 1
            if attempt['outcome'] == 'accepted' and found:
                benign += 1
    failures = []
    for (level, outcome), n in sorted(final.items(), key=lambda kv: (kv[0][0], -kv[1])):
        failures.append({'level': level, 'stage': 'final', 'outcome': outcome,
                         'duel_category': DUEL.get(outcome, outcome), 'runs': n})
    for (level, outcome), n in sorted(first.items(), key=lambda kv: (kv[0][0], -kv[1])):
        failures.append({'level': level, 'stage': 'first_attempt', 'outcome': outcome,
                         'duel_category': DUEL.get(outcome, outcome), 'runs': n})
    trans = [{'first_attempt': a, 'second_attempt': b, 'runs': n}
             for (a, b), n in sorted(transitions.items(), key=lambda kv: -kv[1])]
    errors = [{'level': level, 'attempt': attempt, 'category': category, 'attempts_with_error': n,
               'attempts_with_pddl': attempts_with_pddl[(level, attempt)],
               'fraction': n / attempts_with_pddl[(level, attempt)]}
              for (level, attempt, category), n in sorted(translation.items())]
    exact_rows = [{'level': level, 'attempt': attempt, 'exact_translations': exact[(level, attempt)],
                   'attempts_with_pddl': n} for (level, attempt), n in sorted(attempts_with_pddl.items())]
    return failures, trans, errors, exact_rows, benign


def pct(values, q):
    values = sorted(values)
    return values[min(len(values) - 1, int(q * len(values)))] if values else None


def cost_table(hybrid_rows):
    out = []
    by_level = defaultdict(list)
    for row in hybrid_rows:
        by_level[row['level']].append(row)
        by_level['overall'].append(row)
    for level, rows in sorted(by_level.items(), key=lambda kv: (kv[0] == 'overall', kv[0])):
        for field in ('generation_seconds', 'llm_seconds', 'solver_seconds', 'prompt_tokens',
                      'output_tokens', 'n_attempts', 'expanded'):
            vals = [r[field] for r in rows if r.get(field) is not None]
            out.append({'level': level, 'metric': field, 'runs': len(vals), 'median': statistics.median(vals),
                        'p95': pct(vals, .95), 'mean': statistics.mean(vals), 'max': max(vals)})
    return out


def reproducibility(hybrid_rows):
    """Por instancia: cuántos PDDL distintos (primer intento) y resultados distintos en 3 semillas."""
    pddl, outcome = defaultdict(set), defaultdict(set)
    for row in hybrid_rows:
        pddl[row['instance_id']].add(row['attempts'][0].get('pddl') or row['attempts'][0]['llm'].get('text'))
        outcome[row['instance_id']].add(row['status'])
    return {'distinct_first_pddl_per_instance': dict(Counter(len(v) for v in pddl.values())),
            'distinct_final_status_per_instance': dict(Counter(len(v) for v in outcome.values()))}


def quality(hybrid_rows, reference):
    """Largo de los planes entregados por el híbrido frente al óptimo de referencia."""
    accepted = [r for r in hybrid_rows if r['status'] == 'ok']
    ratios = [r['plan_length'] / reference[r['instance_id']]['optimal_length'] for r in accepted]
    return {'accepted': len(accepted),
            'optimal': sum(r['plan_length'] == reference[r['instance_id']]['optimal_length'] for r in accepted),
            'shorter_than_optimal': sum(x < 1 for x in ratios),
            'length_ratio_mean': statistics.mean(ratios) if ratios else None,
            'length_ratio_max': max(ratios) if ratios else None}


def write_csv(path, rows):
    with path.open('x', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def plot(instances, boot, failures, errors, figures):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    levels = sorted({v['level'] for v in instances.values()})
    get = lambda variant, metric, level: next(r for r in boot if r['variant'] == variant
                                              and r['metric'] == metric and r['level'] == level)
    colors = {'full': '#009e73', 'no_repair': '#56b4e9', 'no_verifier': '#e69f00',
              'no_solver': '#0072b2', 'classical': '#d55e00'}

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    for ax, metric, title in ((axes[0], 'valid', 'Planes válidos'),
                              (axes[1], 'silent_wrong', 'Planes entregados pero inválidos (silenciosos)')):
        shown = ['classical', 'full', 'no_repair', 'no_verifier', 'no_solver']
        width = .8 / len(shown)
        for k, variant in enumerate(shown):
            data = [get(variant, metric, lv) for lv in levels]
            xs = [i + (k - (len(shown) - 1) / 2) * width for i in range(len(levels))]
            means = [d['mean'] for d in data]
            err = [[m - d['ci_low'] for m, d in zip(means, data)], [d['ci_high'] - m for m, d in zip(means, data)]]
            ax.bar(xs, means, width, yerr=err, capsize=2, color=colors[variant], label=LABELS[variant])
        ax.set_xticks(range(len(levels)), [f'{lv} paq.' for lv in levels])
        ax.set_ylim(0, 1.05)
        ax.set_ylabel('Fracción de las 3 semillas, media por instancia')
        ax.set_title(title, fontsize=10)
    handles, names = axes[0].get_legend_handles_labels()
    fig.legend(handles, names, fontsize=8, loc='lower center', ncol=len(names), frameon=False)
    fig.suptitle('Ablación del híbrido y comparación: IC bootstrap 95 % por instancia', fontsize=11)
    plt.tight_layout(rect=(0, .07, 1, 1))
    plt.savefig(figures / '06-hybrid-ablation.png', dpi=150)
    plt.close()

    final = [r for r in failures if r['stage'] == 'final']
    outcomes = sorted({r['outcome'] for r in final}, key=lambda o: (o != 'accepted', o))
    palette = ['#009e73', '#d55e00', '#e69f00', '#cc79a7', '#0072b2', '#56b4e9', '#999999', '#000000']
    plt.figure(figsize=(7, 4.2))
    bottom = [0] * len(levels)
    for color, outcome in zip(palette, outcomes):
        vals = [sum(r['runs'] for r in final if r['level'] == lv and r['outcome'] == outcome) / (len(SEEDS) * 25)
                for lv in levels]
        plt.bar([f'{lv} paq.' for lv in levels], vals, bottom=bottom, color=color,
                label=f'{outcome} ({DUEL.get(outcome, outcome)})')
        bottom = [b + v for b, v in zip(bottom, vals)]
    plt.ylabel('Fracción de ejecuciones (75 por nivel)')
    plt.title('Híbrido: resultado final por nivel', fontsize=11)
    plt.legend(fontsize=7, loc='upper left', bbox_to_anchor=(1, 1))
    plt.tight_layout()
    plt.savefig(figures / '07-hybrid-failures.png', dpi=150)
    plt.close()

    first = [r for r in errors if r['attempt'] == 1]
    categories = Counter()
    for r in first:
        categories[r['category']] += r['attempts_with_error']
    top = [c for c, _ in categories.most_common(8)]
    plt.figure(figsize=(8, 4.2))
    width = .8 / len(levels)
    for k, lv in enumerate(levels):
        vals = [next((r['fraction'] for r in first if r['level'] == lv and r['category'] == c), 0) for c in top]
        ys = [i + (k - (len(levels) - 1) / 2) * width for i in range(len(top))]
        plt.barh(ys, vals, width, label=f'{lv} paq.')
    plt.yticks(range(len(top)), top, fontsize=8)
    plt.gca().invert_yaxis()
    plt.xlabel('Fracción de primeros intentos con ese error (contra el PDDL de referencia)')
    plt.title('Errores de traducción del LLM, primer intento', fontsize=11)
    plt.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig(figures / '08-translation-errors.png', dpi=150)
    plt.close()


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--instances', type=Path, default=ROOT / 'data' / 'instances.json')
    p.add_argument('--hybrid', type=Path, default=ROOT / 'results' / 'hybrid.jsonl')
    p.add_argument('--direct', type=Path, default=ROOT / 'results' / 'direct-final-evaluated.jsonl')
    p.add_argument('--classical', type=Path, default=ROOT / 'results' / 'classical-pddl-evaluated.jsonl')
    p.add_argument('--reference', type=Path, default=ROOT / 'data' / 'reference_plans.json')
    p.add_argument('--output', type=Path, required=True, help='directorio nuevo para las tablas')
    p.add_argument('--figures', type=Path, required=True, help='directorio para 06-08-*.png (no sobrescribe)')
    args = p.parse_args(argv)
    instances = {i['id']: i for i in json.loads(args.instances.read_text(encoding='utf-8'))}
    hybrid_rows, direct_rows, classical_rows = (load_jsonl(args.hybrid), load_jsonl(args.direct),
                                                load_jsonl(args.classical))
    for name, rows in (('hybrid', hybrid_rows), ('direct', direct_rows), ('classical', classical_rows)):
        check_complete(instances, rows, name)
    figure_names = ['06-hybrid-ablation.png', '07-hybrid-failures.png', '08-translation-errors.png']
    if args.output.exists() or any((args.figures / n).exists() for n in figure_names):
        raise FileExistsError('el directorio de salida o las figuras ya existen')
    derived = derive(instances, hybrid_rows, direct_rows, classical_rows)
    boot, per_seed = ablation_tables(instances, derived)
    failures, transitions, errors, exact_rows, benign = failure_tables(instances, hybrid_rows)
    args.output.mkdir(parents=True)
    args.figures.mkdir(parents=True, exist_ok=True)
    with (args.output / 'ablation-runs.jsonl').open('x', encoding='utf-8', newline='\n') as f:
        for row in derived:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')
    write_csv(args.output / 'ablation.csv', boot)
    write_csv(args.output / 'ablation-by-seed.csv', per_seed)
    write_csv(args.output / 'failures.csv', failures)
    write_csv(args.output / 'repair-transitions.csv', transitions)
    write_csv(args.output / 'translation-errors.csv', errors)
    write_csv(args.output / 'exact-translations.csv', exact_rows)
    write_csv(args.output / 'cost.csv', cost_table(hybrid_rows))
    meta = {'method': 'Variants rebuilt from the logged attempts of the full hybrid run (no new LLM calls). '
                      'Mean over seeds within each instance; percentile bootstrap over instances, 5000 '
                      'replicates, seed 4004 (same as compare_official.py). Wilson intervals per seed '
                      'in ablation-by-seed.csv. Zero-width intervals mean identical observations, not certainty.',
            'accepted_with_inexact_translation': benign,
            'plan_quality': quality(hybrid_rows, json.loads(args.reference.read_text(encoding='utf-8'))),
            'reproducibility': reproducibility(hybrid_rows),
            'inputs_sha256': {path.relative_to(ROOT).as_posix(): text_sha256(path)
                              for path in (args.instances, args.hybrid, args.direct, args.classical, args.reference)},
            'inputs_sha256_method': 'SHA-256 of input bytes with CRLF normalized to LF'}
    (args.output / 'summary.json').write_text(json.dumps(meta, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    plot(instances, boot, failures, errors, args.figures)
    print(f'tablas -> {args.output}; figuras -> {", ".join(figure_names)}')


if __name__ == '__main__':
    main()
