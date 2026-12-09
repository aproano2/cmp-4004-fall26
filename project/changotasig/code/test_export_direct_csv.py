import csv
import json
import tempfile
import unittest
from pathlib import Path

import export_direct_csv as exporter


class ExportTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.source = Path(self.temp.name) / "run.jsonl"
        self.output = Path(self.temp.name) / "run.csv"
        self.row = {
            "instance_id": "uno", "arm": "direct", "seed": 1, "status": "ok",
            "error": None, "plan": {"actions": []},
            "raw_response": {"response": "línea, \"quoted\"\nnext"},
            "request": {"model": "qwen", "prompt": "hola\nworld"},
            "url": "http://localhost", "cache_key": "abc", "cached": False,
            "elapsed_seconds": 1.5, "generation_seconds": 1.3,
            "cache_lookup_seconds": 0.01, "prompt_eval_count": 12,
            "eval_count": 3, "run_config_hash": "hash", "extra": [1, 2],
        }

    def test_round_trip_and_original_preserved(self):
        original = json.dumps(self.row, ensure_ascii=False) + "\n"
        self.source.write_text(original, encoding="utf-8")
        exporter.export(self.source, self.output)
        with self.output.open(encoding="utf-8", newline="") as file:
            rows = list(csv.DictReader(file))
        self.assertEqual(len(rows), 1)
        self.assertEqual(json.loads(rows[0]["row_json"]), self.row)
        self.assertEqual(json.loads(rows[0]["raw_response"]), self.row["raw_response"])
        self.assertEqual(json.loads(rows[0]["plan"]), self.row["plan"])
        self.assertEqual(self.source.read_text(encoding="utf-8"), original)
        with self.assertRaises(FileExistsError):
            exporter.export(self.source, self.output)

    def test_invalid_and_incomplete_rows_are_rejected_before_output(self):
        good = json.dumps(self.row) + "\n"
        for bad in ('{bad}\n', json.dumps(self.row), '{}\n', '[]\n', '\n'):
            with self.subTest(bad=bad):
                self.source.write_text(good + bad, encoding="utf-8")
                with self.assertRaises(ValueError):
                    exporter.export(self.source, self.output)
                self.assertFalse(self.output.exists())

    def test_failure_row_and_multiple_rows(self):
        failure = dict(self.row, status="timeout", error="timeout", plan=None,
                       raw_response=None, generation_seconds=None)
        self.source.write_text("".join(json.dumps(row) + "\n" for row in (self.row, failure)))
        exporter.export(self.source, self.output)
        with self.output.open(newline="", encoding="utf-8") as file:
            rows = list(csv.DictReader(file))
        self.assertEqual([row["status"] for row in rows], ["ok", "timeout"])
        self.assertIsNone(json.loads(rows[1]["raw_response"]))
        self.assertEqual(json.loads(rows[1]["row_json"]), failure)


if __name__ == "__main__":
    unittest.main()
