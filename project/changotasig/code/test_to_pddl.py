import tempfile
import unittest
from pathlib import Path

from evaluate_direct import evaluate_plan
from to_pddl import DOMAIN_FILE, action_from_pddl, main, plan_from_pddl, problem_pddl

try:
    from pyperplan import grounding
    from pyperplan.pddl.parser import Parser
    from pyperplan.search import breadth_first_search
    HAVE_PYPERPLAN = True
except ImportError:
    HAVE_PYPERPLAN = False


def tiny(capacity):
    """Un camión en a, dos paquetes de a a b. Óptimo: 5 acciones con capacidad 2, 7 con 1."""
    return {'id': f'tiny-c{capacity}', 'level': 2, 'locations': ['a', 'b'],
            'roads': [['a', 'b']], 'trucks': {'t1': 'a'}, 'capacity': capacity,
            'packages': {'p1': {'origin': 'a', 'destination': 'b'},
                         'p2': {'origin': 'a', 'destination': 'b'}}}


class ProblemTextTest(unittest.TestCase):
    def test_facts(self):
        text = problem_pddl(tiny(2))
        for fact in ['(road a b)', '(road b a)', '(next n0 n1)', '(next n1 n2)',
                     '(truck-at t1 a)', '(load-level t1 n0)', '(pkg-at p1 a)',
                     '(:domain logistics-capacity)', 'n0 n1 n2 - level']:
            self.assertIn(fact, text)
        goal = text.split(':goal')[1]
        self.assertIn('(pkg-at p1 b)', goal)
        self.assertIn('(pkg-at p2 b)', goal)
        self.assertNotIn('(next n2', text)  # no se puede pasar de la capacidad

    def test_deterministic(self):
        self.assertEqual(problem_pddl(tiny(2)), problem_pddl(tiny(2)))

    def test_rejects_bad_names(self):
        bad = tiny(1)
        bad['locations'] = ['a', 'B b']
        with self.assertRaises(ValueError):
            problem_pddl(bad)

    def test_never_overwrites(self):
        import json
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / 'i.json'
            src.write_text(json.dumps([tiny(1)]))
            out = Path(tmp) / 'pddl'
            main([str(src), str(out)])
            self.assertTrue((out / 'tiny-c1.pddl').exists())
            with self.assertRaises(FileExistsError):
                main([str(src), str(out)])


class PlanConversionTest(unittest.TestCase):
    def test_actions(self):
        self.assertEqual(action_from_pddl('(drive t1 a b)'),
                         {'action': 'drive', 'truck': 't1', 'from': 'a', 'to': 'b'})
        self.assertEqual(action_from_pddl('(LOAD t1 p1 a n0 n1)'),
                         {'action': 'load', 'truck': 't1', 'package': 'p1', 'location': 'a'})
        self.assertEqual(action_from_pddl('(unload t1 p1 b n0 n1)'),
                         {'action': 'unload', 'truck': 't1', 'package': 'p1', 'location': 'b'})
        with self.assertRaises(ValueError):
            action_from_pddl('(fly t1 a b)')

    def test_converted_plan_passes_verifier(self):
        ops = ['(load t1 p1 a n0 n1)', '(load t1 p2 a n1 n2)', '(drive t1 a b)',
               '(unload t1 p1 b n1 n2)', '(unload t1 p2 b n0 n1)']
        self.assertEqual(evaluate_plan(tiny(2), plan_from_pddl(ops)), (None, None, None))
        # El mismo plan viola la capacidad 1 y el verificador lo rechaza.
        self.assertEqual(evaluate_plan(tiny(1), plan_from_pddl(ops))[0], 'load_capacity')


@unittest.skipUnless(HAVE_PYPERPLAN, 'pyperplan no está instalado')
class PyperplanTest(unittest.TestCase):
    """El dominio y el problema se leen con pyperplan y el plan óptimo respeta la capacidad.

    Aquí se usa la BFS de pyperplan solo como comprobación del modelo PDDL;
    el enfoque clásico usa nuestra propia BFS.
    """

    def solve(self, instance):
        with tempfile.TemporaryDirectory() as tmp:
            problem = Path(tmp) / 'problem.pddl'
            problem.write_text(problem_pddl(instance), encoding='utf-8')
            parser = Parser(str(DOMAIN_FILE), str(problem))
            domain = parser.parse_domain()
            task = grounding.ground(parser.parse_problem(domain))
            ops = breadth_first_search(task)
        self.assertIsNotNone(ops)
        return plan_from_pddl([op.name for op in ops])

    def test_capacity_changes_optimal_length(self):
        for capacity, optimal in ((2, 5), (1, 7)):
            plan = self.solve(tiny(capacity))
            self.assertEqual(evaluate_plan(tiny(capacity), plan), (None, None, None))
            self.assertEqual(len(plan['actions']), optimal)

    def test_generated_instances_are_solved_validly(self):
        from generate_instances import generate
        for inst in generate([2])[:5]:
            plan = self.solve(inst)
            self.assertEqual(evaluate_plan(inst, plan), (None, None, None), inst['id'])


if __name__ == '__main__':
    unittest.main()
