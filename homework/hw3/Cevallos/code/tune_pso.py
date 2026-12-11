"""Compare PSO hyperparameter tuners and retain raw runs and Ollama responses."""
import argparse
import csv
import itertools
import json
import time
from pathlib import Path
from urllib.request import Request, urlopen

import numpy as np

from algos_continuous import particle_swarm
from budget import Budget, BudgetExhausted
from problems import Continuous

ROOT = Path(__file__).resolve().parents[1]
CAP = 50_000
CHECKPOINTS = [500, 5_000, 25_000, CAP]
TUNE_SEEDS = range(2000, 2005)
TEST_SEEDS = range(3000, 3010)
CATALOG = list(itertools.product([0.4, 0.6, 0.729, 0.9, 1.0],
                                 [0.5, 1.0, 1.49445, 2.0, 2.5], [40]))
GRID = [CATALOG.index((w, c, 40)) for w, c in
        itertools.product([0.4, 0.729, 1.0], [0.5, 1.49445, 2.5])]


def evaluate(problem, candidate, seeds):
    w, c, swarm = CATALOG[candidate]
    rows = []
    for seed in seeds:
        budget = Budget(problem, CAP)
        start = time.perf_counter()
        try:
            particle_swarm(budget, np.random.default_rng(seed), swarm=swarm,
                           w=w, c1=c, c2=c)
        except BudgetExhausted:
            pass
        assert budget.used == CAP
        values = budget.trace(CHECKPOINTS)
        assert np.all(np.isfinite(values))
        rows.append(dict(seed=seed, cap=CAP, evals_used=budget.used,
                         candidate=candidate, w=w, c1=c, c2=c, swarm=swarm,
                         wall_s=time.perf_counter() - start,
                         **{f'error_{n}': float(v) for n, v in zip(CHECKPOINTS, values)}))
    return rows


def propose(problem, history, model, path, replay, fallback_rng):
    available = {i: config for i, config in enumerate(CATALOG) if i not in history}
    prompt = (
        f'Tune particle swarm on shifted multimodal Rastrigin or narrow-valley '
        f'Rosenbrock. Current problem: {problem}, dimension 10. Minimize final error. '
        'w is inertia, c is both acceleration coefficients, swarm size is fixed. '
        f'Each prior result gives median error over 5 fixed seeds after evaluations '
        f'{CHECKPOINTS}. History by candidate ID: {json.dumps(history)}. '
        f'Untried IDs mapped to [w, c, swarm]: {json.dumps(available)}. '
        'Choose one untried ID. Return JSON with integer id and a short reason.'
    )
    if replay:
        record = json.loads(path.read_text())
        if record['prompt'] != prompt or record['model'] != model:
            raise ValueError(f'Cache does not match request: {path}')
        selected = record['selected_id']
        if not record['valid']:
            fallback = int(fallback_rng.choice(list(available)))
            if selected != fallback:
                raise ValueError(f'Cache fallback does not match: {path}')
        if selected not in available:
            raise ValueError(f'Cached candidate is unavailable: {path}')
        return selected
    data = dict(model=model, prompt=prompt, stream=False, format='json',
                options=dict(temperature=0, seed=2026, num_predict=100))
    req = Request('http://127.0.0.1:11434/api/generate',
                  json.dumps(data).encode(), {'Content-Type': 'application/json'})
    start = time.perf_counter()
    with urlopen(req, timeout=180) as response:
        raw = json.load(response)
    elapsed = time.perf_counter() - start
    valid = False
    try:
        proposed = json.loads(raw['response'])['id']
        valid = type(proposed) is int and proposed in available
    except (ValueError, TypeError, KeyError):
        proposed = None
    selected = proposed if valid else int(fallback_rng.choice(list(available)))
    record = dict(model=model, prompt=prompt, response=raw, wall_s=elapsed,
                  valid=valid, selected_id=selected)
    path.write_text(json.dumps(record, indent=2) + '\n')
    return selected


def run(model, replay):
    cache = ROOT / '.llm_cache'
    cache.mkdir(exist_ok=True)
    master_rng = np.random.default_rng(2026)
    all_rows = []
    for name in ('rastrigin', 'rosenbrock'):
        problem = Continuous(name, 10)
        plans = {'grid': GRID, 'random': master_rng.choice(len(CATALOG), len(GRID),
                                                           replace=False), 'llm': None}
        for method, plan in plans.items():
            history = {}
            for trial in range(len(GRID)):
                candidate = int(plan[trial]) if plan is not None else propose(
                    name, history, model, cache / f'{name}_{trial + 1:02d}.json',
                    replay, master_rng)
                rows = evaluate(problem, candidate, TUNE_SEEDS)
                history[candidate] = [float(np.median([r[f'error_{n}'] for r in rows]))
                                      for n in CHECKPOINTS]
                all_rows.extend(dict(problem=name, tuner=method, phase='tune',
                                     trial=trial + 1, **r) for r in rows)
                print(name, method, trial + 1, candidate, history[candidate][-1],
                      flush=True)
            winner = min(history, key=lambda i: history[i][-1])
            rows = evaluate(problem, winner, TEST_SEEDS)
            all_rows.extend(dict(problem=name, tuner=method, phase='test',
                                 trial=0, **r) for r in rows)
    filename = 'llm_pso_replay.csv' if replay else 'llm_pso_runs.csv'
    with (ROOT / 'results' / filename).open('w', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=all_rows[0])
        writer.writeheader()
        writer.writerows(all_rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', default='qwen2.5:3b')
    parser.add_argument('--replay', action='store_true')
    args = parser.parse_args()
    run(args.model, args.replay)
