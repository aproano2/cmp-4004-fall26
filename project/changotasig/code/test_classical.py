import itertools
import json
import unittest
from pathlib import Path

from classical import bfs
from evaluate_direct import evaluate_plan
from generate_direct_eval import generate

ROOT = Path(__file__).resolve().parent.parent


def base(**changes):
    instance = {'id': 'i', 'locations': ['a', 'b', 'c'], 'roads': [['a', 'b'], ['b', 'c']],
                'trucks': {'t': 'a'}, 'capacity': 1,
                'packages': {'p': {'origin': 'a', 'destination': 'c'}}}
    instance.update(changes)
    return instance


class ClassicalTests(unittest.TestCase):
    def test_example_plan_is_valid_and_optimal(self):
        instance = json.loads((ROOT / 'data' / 'example.json').read_text(encoding='utf-8'))
        result = bfs(instance)
        self.assertEqual(result['status'], 'ok')
        self.assertEqual(evaluate_plan(instance, result['plan'])[0], None)
        self.assertEqual(result['plan_length'], 6)  # two independent load-drive-unload deliveries

    def test_capacity_forces_return_trip(self):
        instance = base(packages={'p': {'origin': 'a', 'destination': 'c'},
                                  'q': {'origin': 'a', 'destination': 'b'}})
        result = bfs(instance)
        self.assertEqual(evaluate_plan(instance, result['plan'])[0], None)
        # Shortest: load q, a-b, unload q, b-a, load p, a-b, b-c, unload p (8 actions).
        # Delivering p first needs 9 (load p, a-b, b-c, unload p, c-b, b-a, load q, a-b, unload q).
        self.assertEqual(result['plan_length'], 8)

    def test_already_solved_and_unsolvable(self):
        self.assertEqual(bfs(base(packages={'p': {'origin': 'c', 'destination': 'c'}}))['plan_length'], 0)
        disconnected = base(roads=[['a', 'b']])
        result = bfs(disconnected)
        self.assertEqual(result['status'], 'unsolvable')
        self.assertIsNone(result['plan'])

    def test_limit_is_reported(self):
        result = bfs(base(), max_expansions=1)
        self.assertEqual(result['status'], 'limit')

    def test_optimal_against_brute_force_on_tiny_instance(self):
        instance = base()
        best = None
        kinds = []
        for t, p, loc in itertools.product(['t'], ['p'], ['a', 'b', 'c']):
            kinds += [{'action': 'load', 'truck': t, 'package': p, 'location': loc},
                      {'action': 'unload', 'truck': t, 'package': p, 'location': loc}]
        kinds += [{'action': 'drive', 'truck': 't', 'from': x, 'to': y}
                  for x, y in [('a', 'b'), ('b', 'a'), ('b', 'c'), ('c', 'b')]]
        for length in range(0, 6):
            if any(evaluate_plan(instance, {'actions': list(seq)})[0] is None
                   for seq in itertools.product(kinds, repeat=length)):
                best = length
                break
        self.assertEqual(bfs(instance)['plan_length'], best)

    def test_all_generated_instances_get_valid_plans(self):
        for instance in generate():
            result = bfs(instance)
            self.assertEqual(result['status'], 'ok', instance['id'])
            self.assertIsNone(evaluate_plan(instance, result['plan'])[0], instance['id'])


if __name__ == '__main__':
    unittest.main()
