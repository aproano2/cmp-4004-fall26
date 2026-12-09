import csv
import json
import tempfile
import unittest
from pathlib import Path

from crosscheck_optimal import compare
from crosscheck_optimal import main as crosscheck_main
from export_jsonl_csv import main as export_main


class CrosscheckTest(unittest.TestCase):
    def test_match_mismatch_and_missing(self):
        reference = {'a': {'level': 2, 'optimal_length': 5}, 'b': {'level': 2, 'optimal_length': 7},
                     'c': {'level': 4, 'optimal_length': 9}}
        other = {'a': 5, 'b': 8, 'd': 3}
        result = compare(reference, other)
        self.assertEqual(result['instances'], 4)
        self.assertEqual(result['matches'], 1)
        self.assertEqual({r['instance_id'] for r in result['mismatches']}, {'b', 'c', 'd'})

    def test_cli_exit_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / 'ref.json').write_text(json.dumps({'a': {'level': 2, 'optimal_length': 5}}))
            (tmp / 'ok.json').write_text(json.dumps({'a': 5}))
            (tmp / 'bad.json').write_text(json.dumps({'a': 6}))
            self.assertEqual(crosscheck_main([str(tmp / 'ref.json'), str(tmp / 'ok.json'),
                                              str(tmp / 'out1.json')]), 0)
            self.assertEqual(crosscheck_main([str(tmp / 'ref.json'), str(tmp / 'bad.json'),
                                              str(tmp / 'out2.json')]), 1)


class ExportTest(unittest.TestCase):
    def test_round_trip_and_no_overwrite(self):
        rows = [{'instance_id': 'a', 'valid': True, 'plan': {'actions': []}},
                {'instance_id': 'b', 'valid': False, 'error': 'x'}]
        with tempfile.TemporaryDirectory() as tmp:
            src, out = Path(tmp) / 'r.jsonl', Path(tmp) / 'r.csv'
            src.write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')
            export_main([str(src), str(out)])
            with out.open(encoding='utf-8', newline='') as f:
                got = list(csv.DictReader(f))
            self.assertEqual([g['instance_id'] for g in got], ['a', 'b'])
            self.assertEqual(json.loads(got[0]['plan']), {'actions': []})
            self.assertEqual(got[1]['error'], 'x')
            self.assertEqual(got[0]['error'], '')
            with self.assertRaises(FileExistsError):
                export_main([str(src), str(out)])

    def test_incomplete_line_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / 'r.jsonl'
            src.write_text('{"a": 1}', encoding='utf-8')
            with self.assertRaises(ValueError):
                export_main([str(src), str(Path(tmp) / 'r.csv')])


if __name__ == '__main__':
    unittest.main()
