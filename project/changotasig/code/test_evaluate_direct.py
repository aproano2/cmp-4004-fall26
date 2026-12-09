import json
import unittest
from pathlib import Path

from evaluate_direct import evaluate_plan, evaluate_row
from generate_direct_eval import generate


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        self.instance = {'id': 'i', 'level': 1, 'locations': ['a', 'b', 'c'],
                         'roads': [['a', 'b'], ['b', 'c']], 'trucks': {'t': 'a'},
                         'capacity': 1, 'packages': {'p': {'origin': 'a', 'destination': 'c'},
                                                    'q': {'origin': 'a', 'destination': 'b'}}}
        self.load = {'action': 'load', 'truck': 't', 'package': 'p', 'location': 'a'}
        self.drive = {'action': 'drive', 'truck': 't', 'from': 'a', 'to': 'b'}

    def check(self, actions, category, index=None):
        actual = evaluate_plan(self.instance, {'actions': actions})
        self.assertEqual(actual[0], category)
        self.assertEqual(actual[2], index)

    def test_valid_deliveries_and_cargo_travel(self):
        actions = [self.load, self.drive,
                   {'action': 'drive', 'truck': 't', 'from': 'b', 'to': 'c'},
                   {'action': 'unload', 'truck': 't', 'package': 'p', 'location': 'c'},
                   {'action': 'drive', 'truck': 't', 'from': 'c', 'to': 'b'},
                   {'action': 'drive', 'truck': 't', 'from': 'b', 'to': 'a'},
                   {'action': 'load', 'truck': 't', 'package': 'q', 'location': 'a'},
                   self.drive,
                   {'action': 'unload', 'truck': 't', 'package': 'q', 'location': 'b'}]
        self.check(actions, None)

    def test_preconditions(self):
        cases = [([{'action': 'drive', 'truck': 't', 'from': 'b', 'to': 'c'}], 'drive_wrong_location', 0),
                 ([{'action': 'drive', 'truck': 't', 'from': 'a', 'to': 'c'}], 'drive_no_road', 0),
                 ([self.load, {'action': 'load', 'truck': 't', 'package': 'q', 'location': 'a'}], 'load_capacity', 1),
                 ([self.load, self.load], 'load_package_location', 1),
                 ([{'action': 'unload', 'truck': 't', 'package': 'p', 'location': 'a'}], 'unload_package_location', 0),
                 ([self.drive, self.load], 'load_truck_location', 1),
                 ([{'action': 'load', 'truck': 'missing', 'package': 'p', 'location': 'a'}], 'unknown_entity', 0),
                 ([{'action': []}], 'malformed_action', 0),
                 ([], 'goal_not_met', None)]
        for actions, category, index in cases:
            with self.subTest(category=category):
                self.check(actions, category, index)

    def test_status_and_malformed(self):
        self.assertEqual(evaluate_plan(self.instance, None)[0], 'malformed_plan')
        for status in ['timeout', 'truncated', 'malformed_plan', 'error']:
            result = evaluate_row(self.instance, {'status': status, 'error': 'detail'})
            self.assertFalse(result['valid'])
            self.assertEqual(result['failure_category'], status)
            self.assertEqual(result['failure_detail'], 'detail')

    def test_dataset_reproducible_connected(self):
        items = generate()
        self.assertEqual(items, json.loads((Path(__file__).resolve().parent.parent / 'data/direct-eval.json').read_text()))
        self.assertEqual(len(items), 100)
        self.assertEqual([sum(x['level'] == n for x in items) for n in range(1, 5)], [25]*4)
        self.assertEqual(len({x['id'] for x in items}), 100)
        for item in items:
            reached = {item['locations'][0]}
            for _ in item['locations']:
                for a, b in item['roads']:
                    if a in reached or b in reached:
                        reached.update((a, b))
            self.assertEqual(reached, set(item['locations']))
            self.assertGreater(item['capacity'], 0)
            self.assertTrue(item['trucks'])
            for package in item['packages'].values():
                self.assertIn(package['origin'], reached)
                self.assertIn(package['destination'], reached)
                self.assertNotEqual(package['origin'], package['destination'])


if __name__ == '__main__':
    unittest.main()
