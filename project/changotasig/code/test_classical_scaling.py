import json
import tempfile
import unittest
from pathlib import Path

from classical_scaling import main, percentile, summarize


def row(inst, level, seed, t, expanded=10, length=5, status='ok', valid=True):
    return {'instance_id': inst, 'level': level, 'seed': seed, 'status': status, 'valid': valid,
            'elapsed_seconds': t, 'expanded': expanded, 'plan_length': length}


class ScalingTest(unittest.TestCase):
    def test_percentile(self):
        self.assertEqual(percentile([1, 2, 3, 4], 0.5), 2.5)
        self.assertEqual(percentile([5], 0.95), 5)

    def test_summary_averages_seeds_then_instances(self):
        rows = [row('a', 2, 1, 1.0), row('a', 2, 2, 3.0), row('b', 2, 1, 4.0), row('b', 2, 2, 4.0),
                row('c', 4, 1, 10.0, expanded=99, length=9)]
        s = summarize(rows)
        level2 = s['levels'][0]
        self.assertEqual(level2['instances'], 2)
        self.assertEqual(level2['elapsed_seconds']['median'], 3.0)  # medias 2.0 y 4.0
        self.assertLessEqual(level2['elapsed_seconds']['mean_ci95_low'], 3.0)
        self.assertGreaterEqual(level2['elapsed_seconds']['mean_ci95_high'], 3.0)
        self.assertEqual(s['levels'][1]['expanded']['max'], 99)
        self.assertEqual(s['slowest_run']['instance_id'], 'c')
        self.assertEqual(summarize(rows), s)  # bootstrap reproducible

    def test_rejects_failures_and_nondeterminism(self):
        with self.assertRaises(ValueError):
            summarize([row('a', 2, 1, 1.0, status='timeout', valid=False)])
        with self.assertRaises(ValueError):
            summarize([row('a', 2, 1, 1.0, expanded=10), row('a', 2, 2, 1.0, expanded=11)])

    def test_cli_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / 'e.jsonl'
            src.write_text(''.join(json.dumps(r) + '\n' for r in
                                   [row('a', 2, 1, 1.0), row('a', 2, 2, 1.2)]), encoding='utf-8')
            prefix = str(Path(tmp) / 'out')
            main([str(src), prefix])
            self.assertTrue(Path(prefix + '.csv').exists())
            with self.assertRaises(FileExistsError):
                main([str(src), prefix])


if __name__ == '__main__':
    unittest.main()
