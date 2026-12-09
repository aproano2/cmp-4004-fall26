import json
import unittest
from pathlib import Path
from unittest import mock

import hybrid
from direct import make_prompt as direct_prompt
from to_pddl import problem_pddl
from translation_diff import diff, lint

ROOT = Path(__file__).resolve().parent.parent
DOMAIN = (ROOT / 'data' / 'pddl' / 'domain.pddl').read_text(encoding='utf-8')
INSTANCE = {'id': 'h1', 'level': 2, 'locations': ['a', 'b', 'c'], 'roads': [['a', 'b'], ['b', 'c']],
            'trucks': {'t1': 'a'}, 'capacity': 1,
            'packages': {'p1': {'origin': 'a', 'destination': 'c'},
                         'p2': {'origin': 'b', 'destination': 'a'}}}


def fake_llm(*texts):
    """Sustituye a generate(): devuelve las respuestas en orden, sin Ollama."""
    replies = iter(texts)

    def generate(prompt, seed, **kwargs):
        return {'status': 'ok', 'text': next(replies), 'cached': False, 'generation_seconds': 1.0,
                'prompt_eval_count': 10, 'eval_count': 5, 'error': None, 'request': {'prompt': prompt}}
    return generate


def run(*texts, max_attempts=2):
    with mock.patch.object(hybrid, 'generate', fake_llm(*texts)):
        return hybrid.run_one(INSTANCE, 1, domain_file=hybrid.DEFAULT_DOMAIN, domain_text=DOMAIN,
                              max_attempts=max_attempts, solver_time_limit=30, prompt_version='v5')


ONE_WAY = problem_pddl(INSTANCE).replace('    (road b a)\n', '')
EXTRA_CAPACITY = problem_pddl(INSTANCE).replace('n0 n1 - level', 'n0 n1 n2 - level') \
                                        .replace('(next n0 n1)', '(next n0 n1)\n    (next n1 n2)')


class PromptTests(unittest.TestCase):
    def test_same_facts_as_direct_prompt(self):
        facts = hybrid.describe(INSTANCE).splitlines()[:-1]  # la última línea es la capacidad
        for line in facts:
            self.assertIn(line, direct_prompt(INSTANCE))

    def test_prompt_never_contains_the_answer(self):
        prompt = hybrid.make_prompt(INSTANCE, DOMAIN)
        self.assertNotIn('(pkg-at p1 c)', prompt)
        self.assertNotIn('(road b c)', prompt)

    def test_extract_pddl_from_markdown(self):
        text = 'Here it is:\n```pddl\n(define (problem x) (:domain d))\n```\nDone.'
        self.assertEqual(hybrid.extract_pddl(text), '(define (problem x) (:domain d))\n')
        self.assertIsNone(hybrid.extract_pddl('no pddl here'))


class CheckerTests(unittest.TestCase):
    def test_reference_translation_is_clean(self):
        self.assertEqual(lint(problem_pddl(INSTANCE)), [])
        self.assertEqual(diff(INSTANCE, problem_pddl(INSTANCE)), {})

    def test_lint_finds_one_way_road_without_the_reference(self):
        self.assertIn('(road a b) is present but (road b a) is missing', lint(ONE_WAY))
        self.assertEqual(diff(INSTANCE, ONE_WAY), {'init:road:missing': 1})

    def test_lint_cannot_see_wrong_capacity_but_diff_can(self):
        self.assertEqual(lint(EXTRA_CAPACITY), [])
        self.assertEqual(diff(INSTANCE, EXTRA_CAPACITY),
                         {'objects:level:extra': 1, 'init:next:extra': 1})


class PipelineTests(unittest.TestCase):
    def test_correct_translation_is_accepted(self):
        row = run(problem_pddl(INSTANCE))
        self.assertEqual(row['status'], 'ok')
        self.assertEqual(row['n_attempts'], 1)
        self.assertEqual(row['plan_length'], len(row['plan']['actions']))

    def test_repair_after_unsolvable_model(self):
        row = run(ONE_WAY, problem_pddl(INSTANCE))
        self.assertEqual([a['outcome'] for a in row['attempts']], ['no_plan', 'accepted'])
        self.assertIn('(road b a) is missing', row['attempts'][0]['repair_reason'])
        self.assertEqual(row['status'], 'ok')

    def test_verifier_rejects_plan_for_wrong_model(self):
        row = run(EXTRA_CAPACITY, max_attempts=1)
        self.assertEqual(row['attempts'][0]['solver']['status'], 'ok')  # el BFS sí encontró plan
        self.assertEqual(row['status'], 'invalid_plan')
        self.assertIsNone(row['plan'])

    def test_parse_error_and_missing_pddl(self):
        row = run('(define (problem h1) (:domain logistics-capacity)', 'sorry')
        self.assertEqual([a['outcome'] for a in row['attempts']], ['parse_error', 'no_pddl'])
        self.assertEqual(row['status'], 'no_pddl')


if __name__ == '__main__':
    unittest.main()
