import unittest

from hybrid_ablation import variant_answer

GOOD = {'actions': ['good']}
BAD = {'actions': ['bad']}


def row(*outcomes):
    attempts = []
    for number, outcome in enumerate(outcomes, 1):
        plan = GOOD if outcome == 'accepted' else BAD if outcome == 'invalid_plan' else None
        attempts.append({'attempt': number, 'outcome': outcome, 'solver': {'plan': plan} if plan else None})
    final = attempts[-1]
    accepted = final['outcome'] == 'accepted'
    return {'attempts': attempts, 'status': 'ok' if accepted else final['outcome'],
            'plan': GOOD if accepted else None}


class VariantTests(unittest.TestCase):
    def check(self, r, expected):
        for variant, answer in expected.items():
            self.assertEqual(variant_answer(r, variant), answer, variant)

    def test_repair_of_unsolvable_model(self):
        self.check(row('no_plan', 'accepted'), {
            'full': ('ok', GOOD), 'no_repair': ('no_plan', None),
            'no_verifier': ('ok', GOOD), 'no_verifier_no_repair': ('no_plan', None)})

    def test_verifier_rejection_becomes_silent_answer_without_verifier(self):
        self.check(row('invalid_plan', 'accepted'), {
            'full': ('ok', GOOD), 'no_repair': ('invalid_plan', None),
            'no_verifier': ('ok', BAD), 'no_verifier_no_repair': ('ok', BAD)})
        self.check(row('invalid_plan', 'invalid_plan'), {
            'full': ('invalid_plan', None), 'no_verifier': ('ok', BAD)})

    def test_unrepairable_failures(self):
        self.check(row('parse_error', 'parse_error'), {
            'full': ('parse_error', None), 'no_repair': ('parse_error', None),
            'no_verifier': ('parse_error', None)})
        self.check(row('solver_timeout'), {
            'full': ('solver_timeout', None), 'no_verifier': ('solver_timeout', None)})
        self.check(row('no_plan', 'solver_timeout'), {
            'no_verifier': ('solver_timeout', None), 'no_verifier_no_repair': ('no_plan', None)})


if __name__ == '__main__':
    unittest.main()
