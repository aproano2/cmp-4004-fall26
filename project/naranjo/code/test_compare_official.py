import random
import unittest

from compare_official import mean_ci, summarize, validate


class ComparisonTests(unittest.TestCase):
    def fixture(self):
        data = [{'id': 'a', 'level': 2}, {'id': 'b', 'level': 2}]
        reference = {i['id']: {'level': 2, 'optimal_length': 1, 'plan': {'actions': [{}]}} for i in data}
        def rows(arm):
            return [{'instance_id': i['id'], 'seed': s, 'level': 2, 'arm': arm,
                     'valid': arm == 'classical' or (i['id'] == 'a' and s == 1),
                     'failure_category': None if arm == 'classical' or (i['id'] == 'a' and s == 1) else 'bad'}
                    for i in data for s in (1, 2, 3)]
        d, c = rows('direct'), rows('classical')
        return data, d, c, [r.copy() for r in d], [r.copy() for r in c], reference

    def test_instance_averaging_and_pairing(self):
        i, d, c = validate(*self.fixture())
        summary = summarize(i, d, c)
        overall = {r['metric']: r for r in summary if r['level'] == 'overall'}
        self.assertAlmostEqual(overall['direct']['mean'], 1 / 6)
        self.assertEqual(overall['direct']['instances'], 2)
        self.assertAlmostEqual(overall['direct_minus_classical']['mean'], -5 / 6)
        self.assertEqual(overall['classical']['mean'], 1)

    def test_reproducible_bootstrap(self):
        self.assertEqual(mean_ci([0, 1, .5], random.Random(8)), mean_ci([0, 1, .5], random.Random(8)))
        self.assertEqual(mean_ci([0, 0], random.Random(8)), (0, 0, 0))

    def test_missing_duplicate_and_changed_source(self):
        data, d, c, rd, rc, ref = self.fixture()
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            validate(data, d[:-1], c, rd, rc, ref)
        with self.assertRaisesRegex(ValueError, 'invalid direct key'):
            validate(data, d + [d[0]], c, rd, rc, ref)
        rd[0]['status'] = 'changed'
        with self.assertRaisesRegex(ValueError, 'preserve'):
            validate(data, d, c, rd, rc, ref)


if __name__ == '__main__':
    unittest.main()
