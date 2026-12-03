"""Summarize held-out PSO scores and measured model costs."""
import csv
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def main():
    with (ROOT / 'results/llm_pso_runs.csv').open() as source:
        rows = list(csv.DictReader(source))
    columns = ('problem', 'tuner', 'candidate', 'w', 'c', 'q1', 'median', 'q3',
               'distinct_scores', 'search_s', 'run_median_s', 'run_p95_s',
               'calls', 'invalid', 'input_tokens', 'output_tokens', 'llm_s')
    with (ROOT / 'results/llm_pso_summary.csv').open('w', newline='') as out:
        writer = csv.writer(out)
        writer.writerow(columns)
        for name in ('rastrigin', 'rosenbrock'):
            calls = [json.loads(path.read_text()) for path in
                     sorted((ROOT / '.llm_cache').glob(f'{name}_*.json'))]
            for method in ('grid', 'random', 'llm'):
                group = [r for r in rows if r['problem'] == name and r['tuner'] == method]
                test = [r for r in group if r['phase'] == 'test']
                tune = [r for r in group if r['phase'] == 'tune']
                assert len(test) == 10 and len(tune) == 45
                scores = [float(r['error_50000']) for r in test]
                latency = [float(r['wall_s']) for r in test]
                logs = calls if method == 'llm' else []
                writer.writerow([
                    name, method, test[0]['candidate'], test[0]['w'], test[0]['c1'],
                    *np.quantile(scores, [.25, .5, .75]), len(set(scores)),
                    sum(float(r['wall_s']) for r in tune),
                    *np.quantile(latency, [.5, .95]), len(logs),
                    sum(not r['valid'] for r in logs),
                    sum(r['response'].get('prompt_eval_count', 0) for r in logs),
                    sum(r['response'].get('eval_count', 0) for r in logs),
                    sum(r['wall_s'] for r in logs),
                ])


if __name__ == '__main__':
    main()
