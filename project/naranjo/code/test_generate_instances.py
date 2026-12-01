import json
import tempfile
import unittest
from collections import deque
from pathlib import Path

from generate_instances import CAPACITY, N_LOCATIONS, N_TRUCKS, generate, main


def connected(instance):
    adj = {l: set() for l in instance['locations']}
    for a, b in instance['roads']:
        adj[a].add(b)
        adj[b].add(a)
    start = instance['locations'][0]
    seen, queue = {start}, deque([start])
    while queue:
        for nb in adj[queue.popleft()] - seen:
            seen.add(nb)
            queue.append(nb)
    return seen == set(instance['locations'])


class GenerateInstancesTest(unittest.TestCase):
    def test_deterministic(self):
        self.assertEqual(generate([2, 4]), generate([2, 4]))

    def test_levels_are_independent(self):
        # Cambiar el último nivel no altera los anteriores.
        a = [i for i in generate([2, 4, 6, 7]) if i['level'] != 7]
        b = [i for i in generate([2, 4, 6, 8]) if i['level'] != 8]
        self.assertEqual(a, b)
        self.assertEqual(generate([2]), [i for i in generate([2, 4]) if i['level'] == 2])

    def test_structure(self):
        instances = generate([2, 4, 6, 7])
        self.assertEqual(len(instances), 100)
        self.assertEqual(len({i['id'] for i in instances}), 100)
        for inst in instances:
            self.assertEqual(len(inst['locations']), N_LOCATIONS)
            self.assertEqual(len(inst['trucks']), N_TRUCKS)
            self.assertEqual(inst['capacity'], CAPACITY)
            self.assertEqual(len(inst['packages']), inst['level'])
            self.assertTrue(connected(inst), inst['id'])
            self.assertTrue(all(len(set(r)) == 2 and set(r) <= set(inst['locations'])
                                for r in inst['roads']))
            self.assertEqual(len({tuple(r) for r in inst['roads']}), len(inst['roads']))
            self.assertTrue(set(inst['trucks'].values()) <= set(inst['locations']))
            for pkg in inst['packages'].values():
                self.assertNotEqual(pkg['origin'], pkg['destination'])

    def test_no_duplicate_content_within_level(self):
        for level in (2, 4):
            insts = generate([level])
            bodies = {json.dumps({k: v for k, v in i.items() if k not in ('id', 'level')},
                                 sort_keys=True) for i in insts}
            self.assertEqual(len(bodies), len(insts))

    def test_never_overwrites(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'instances.json'
            main(['--packages', '2', '--output', str(out)])
            self.assertEqual(len(json.loads(out.read_text())), 25)
            with self.assertRaises(FileExistsError):
                main(['--packages', '2', '--output', str(out)])

    def test_rejects_bad_levels(self):
        with self.assertRaises(ValueError):
            generate([2, 2])


if __name__ == '__main__':
    unittest.main()
