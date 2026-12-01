import json
import tempfile
import unittest
from collections import namedtuple
from pathlib import Path

from classical_pddl import bfs, main, solve
from evaluate_direct import evaluate_row
from to_pddl import DOMAIN_FILE, problem_pddl

try:
    import pyperplan  # noqa: F401
    HAVE_PYPERPLAN = True
except ImportError:
    HAVE_PYPERPLAN = False

Op = namedtuple('Op', 'name preconditions add_effects del_effects')
Task = namedtuple('Task', 'initial_state goals operators')


def move(a, b):
    return Op(f'(move {a} {b})', frozenset({f'at-{a}'}), frozenset({f'at-{b}'}),
              frozenset({f'at-{a}'}))


def graph_task(edges, start, goal):
    ops = [move(a, b) for a, b in edges] + [move(b, a) for a, b in edges]
    return Task(frozenset({f'at-{start}'}), frozenset({f'at-{goal}'}), ops)


def tiny(capacity):
    """Un camión en a, dos paquetes de a a b. Óptimo: 5 acciones con capacidad 2, 7 con 1."""
    return {'id': f'tiny-c{capacity}', 'level': 2, 'locations': ['a', 'b'],
            'roads': [['a', 'b']], 'trucks': {'t1': 'a'}, 'capacity': capacity,
            'packages': {'p1': {'origin': 'a', 'destination': 'b'},
                         'p2': {'origin': 'a', 'destination': 'b'}}}


class BfsTest(unittest.TestCase):
    def test_finds_shortest_plan(self):
        # Camino largo a-b-c-d-e y atajo a-x-e: el óptimo tiene 2 acciones.
        task = graph_task([('a', 'b'), ('b', 'c'), ('c', 'd'), ('d', 'e'), ('a', 'x'), ('x', 'e')],
                          'a', 'e')
        out = bfs(task, 10)
        self.assertEqual(out['status'], 'ok')
        self.assertEqual(out['plan'], ['(move a x)', '(move x e)'])

    def test_goal_already_true(self):
        out = bfs(graph_task([('a', 'b')], 'a', 'a'), 10)
        self.assertEqual((out['status'], out['plan']), ('ok', []))

    def test_proves_no_plan(self):
        out = bfs(graph_task([('a', 'b'), ('c', 'd')], 'a', 'd'), 10)
        self.assertEqual((out['status'], out['plan']), ('no_plan', None))
        self.assertEqual(out['stored'], 2)  # exploró todo lo alcanzable: a y b

    def test_timeout(self):
        out = bfs(graph_task([('a', 'b'), ('b', 'c')], 'a', 'c'), 0.0, check_every=1)
        self.assertEqual((out['status'], out['plan']), ('timeout', None))

    def test_operator_without_preconditions(self):
        jump = Op('(jump)', frozenset(), frozenset({'at-z'}), frozenset({'at-a'}))
        task = Task(frozenset({'at-a'}), frozenset({'at-z'}), [jump])
        self.assertEqual(bfs(task, 10)['plan'], ['(jump)'])


@unittest.skipUnless(HAVE_PYPERPLAN, 'pyperplan no está instalado')
class SolveTest(unittest.TestCase):
    def solve_instance(self, instance):
        with tempfile.TemporaryDirectory() as tmp:
            problem = Path(tmp) / 'problem.pddl'
            problem.write_text(problem_pddl(instance), encoding='utf-8')
            return solve(DOMAIN_FILE, problem, 60)

    def test_capacity_and_optimality(self):
        for capacity, optimal in ((2, 5), (1, 7)):
            out = self.solve_instance(tiny(capacity))
            self.assertEqual(out['status'], 'ok')
            self.assertEqual(out['plan_length'], optimal)
            row = evaluate_row(tiny(capacity), {**out, 'instance_id': 'x', 'seed': 1})
            self.assertTrue(row['valid'], row)

    def test_generated_instances(self):
        from generate_instances import generate
        for inst in generate([2, 4])[::10]:
            out = self.solve_instance(inst)
            self.assertEqual(out['status'], 'ok', inst['id'])
            self.assertTrue(evaluate_row(inst, out)['valid'], inst['id'])

    def test_malformed_problem_is_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            problem = Path(tmp) / 'bad.pddl'
            problem.write_text('(define (problem x) (:domain logistics-capacity)', encoding='utf-8')
            out = solve(DOMAIN_FILE, problem, 10)
        self.assertEqual(out['status'], 'error')
        self.assertIsNone(out['plan'])

    def test_cli_rows_are_evaluable(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            instances = [tiny(1), tiny(2)]
            (tmp / 'i.json').write_text(json.dumps(instances), encoding='utf-8')
            for inst in instances:
                (tmp / f'{inst["id"]}.pddl').write_text(problem_pddl(inst), encoding='utf-8')
            out = tmp / 'out.jsonl'
            main([str(tmp / 'i.json'), '--output', str(out), '--pddl-dir', str(tmp),
                  '--seeds', '1', '2'])
            rows = [json.loads(line) for line in out.read_text(encoding='utf-8').splitlines()]
            self.assertEqual(len(rows), 4)
            by_id = {i['id']: i for i in instances}
            self.assertTrue(all(evaluate_row(by_id[r['instance_id']], r)['valid'] for r in rows))
            with self.assertRaises(FileExistsError):
                main([str(tmp / 'i.json'), '--output', str(out), '--pddl-dir', str(tmp)])


if __name__ == '__main__':
    unittest.main()
