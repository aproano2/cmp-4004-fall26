import unittest

from analyze_direct import analyze, wilson


class AnalysisTests(unittest.TestCase):
    def setUp(self):
        self.instances = [{'id': 'a', 'level': 1}, {'id': 'b', 'level': 1}]
        self.rows = [
            {'instance_id': 'a', 'level': 1, 'seed': 1, 'valid': True,
             'failure_category': None, 'cached': False, 'generation_seconds': 2},
            {'instance_id': 'b', 'level': 1, 'seed': 1, 'valid': False,
             'failure_category': 'invalid_action', 'cached': True, 'generation_seconds': 100},
        ]

    def test_summary_and_timing(self):
        group = analyze(self.instances, self.rows)[0]
        self.assertEqual(group['instances'], 2)
        self.assertEqual(group['fraction_valid'], 0.5)
        self.assertEqual(group['failure_categories'], {'invalid_action': 1})
        self.assertEqual(group['fresh_generation_time_n'], 1)
        self.assertEqual(group['fresh_generation_seconds_mean'], 2)
        self.assertAlmostEqual(group['wilson_95_low'], 0.0945312057)
        self.assertAlmostEqual(group['wilson_95_high'], 0.9054687943)

    def test_boundaries(self):
        low, high = wilson(0, 25)
        self.assertEqual(low, 0)
        self.assertAlmostEqual(high, 0.13319225, places=6)
        self.assertEqual(wilson(25, 25)[1], 1)
        self.assertEqual(wilson(0, 0), (None, None))

    def test_duplicates_and_missing(self):
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            analyze(self.instances, self.rows + [self.rows[0]])
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            analyze(self.instances, self.rows[:1])

    def test_bad_verdict(self):
        self.rows[0]['valid'] = 'false'
        with self.assertRaisesRegex(ValueError, 'boolean'):
            analyze(self.instances, self.rows)

    def test_multiple_seeds_not_pooled(self):
        self.rows += [{**row, 'seed': 2} for row in self.rows]
        result = analyze(self.instances, self.rows)
        self.assertEqual(len(result), 4)
        self.assertTrue(all(group['instances'] == 2 for group in result))


if __name__ == '__main__':
    unittest.main()
