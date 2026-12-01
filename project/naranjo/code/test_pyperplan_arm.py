import json
import unittest
from pathlib import Path

from classical import bfs
from evaluate_direct import evaluate_plan
from generate_direct_eval import generate
from pddl import op_to_action, to_problem

ROOT = Path(__file__).resolve().parent.parent

try:
    from pyperplan_arm import solve, solve_with_limit
    import pyperplan  # noqa: F401
    HAVE_PYPERPLAN = True
except ImportError:
    HAVE_PYPERPLAN = False


class TranslationTests(unittest.TestCase):
    def test_problem_lists_both_road_directions_and_capacity_levels(self):
        instance = json.loads((ROOT / 'data' / 'example.json').read_text(encoding='utf-8'))
        text = to_problem(instance)
        self.assertIn('(road loc-a loc-b)', text)
        self.assertIn('(road loc-b loc-a)', text)
        self.assertIn('(next n1 n2)', text)
        self.assertNotIn('n3', text)

    def test_names_must_be_lowercase_identifiers(self):
        instance = json.loads((ROOT / 'data' / 'example.json').read_text(encoding='utf-8'))
        instance['locations'][0] = 'A'
        with self.assertRaises(ValueError):
            to_problem(instance)

    def test_operator_translation(self):
        self.assertEqual(op_to_action('(load truck-t1 pkg-p1 loc-a n0 n1)'),
                         {'action': 'load', 'truck': 't1', 'package': 'p1', 'location': 'a'})
        self.assertEqual(op_to_action('(drive truck-t1 loc-a loc-b)'),
                         {'action': 'drive', 'truck': 't1', 'from': 'a', 'to': 'b'})


@unittest.skipUnless(HAVE_PYPERPLAN, 'pyperplan not installed')
class PyperplanTests(unittest.TestCase):
    def test_astar_lmcut_matches_bfs_optimum(self):
        # Levels 1-3 keep the test fast; the full comparison is in the README.
        for instance in generate()[:75:3]:
            result = solve(to_problem(instance), 'astar', 'lmcut')
            self.assertEqual(result['status'], 'ok', instance['id'])
            self.assertIsNone(evaluate_plan(instance, result['plan'])[0], instance['id'])
            self.assertEqual(result['plan_length'], bfs(instance)['plan_length'], instance['id'])

    def test_capacity_is_enforced(self):
        instance = {'id': 'i', 'locations': ['a', 'b'], 'roads': [['a', 'b']], 'trucks': {'t': 'a'},
                    'capacity': 1, 'packages': {'p': {'origin': 'a', 'destination': 'b'},
                                                'q': {'origin': 'a', 'destination': 'b'}}}
        result = solve(to_problem(instance), 'astar', 'lmcut')
        self.assertIsNone(evaluate_plan(instance, result['plan'])[0])
        self.assertEqual(result['plan_length'], 7)  # load, drive, unload, drive back, load, drive, unload

    def test_unsolvable_and_time_limit(self):
        instance = {'id': 'i', 'locations': ['a', 'b'], 'roads': [], 'trucks': {'t': 'a'},
                    'capacity': 1, 'packages': {'p': {'origin': 'a', 'destination': 'b'}}}
        self.assertEqual(solve(to_problem(instance), 'astar', 'lmcut')['status'], 'unsolvable')
        hard = generate()[-1]
        self.assertEqual(solve_with_limit(to_problem(hard), 'bfs', None, 0.01)['status'], 'limit')


if __name__ == '__main__':
    unittest.main()
