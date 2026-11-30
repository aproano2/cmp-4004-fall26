import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import direct


INSTANCE = {"id": "one", "locations": ["a", "b"], "roads": [["a", "b"]],
            "trucks": {"t": "a"}, "capacity": 2,
            "packages": {"p": {"origin": "a", "destination": "b"}}}
RESPONSE = {"response": '{"actions": []}', "prompt_eval_count": 42, "eval_count": 5}


class DirectTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.cache = Path(self.directory.name) / "cache"
        self.options = dict(model="qwen2.5:3b", url="http://localhost/api/generate",
                            timeout=1, temperature=0, num_predict=100,
                            cache_dir=self.cache)

    @staticmethod
    def reply(response=RESPONSE):
        return io.BytesIO(json.dumps(response).encode())

    def test_prompt_contains_instance_and_rules(self):
        prompt = direct.make_prompt(INSTANCE)
        self.assertIn('Package "p" starts at "a" and must be delivered to "b".', prompt)
        self.assertIn('A road connects "a" and "b".', prompt)
        self.assertIn('Truck "t" starts at "a".', prompt)
        self.assertIn("undirected", prompt)
        self.assertIn("at most 2", prompt)
        self.assertIn('"actions"', prompt)

    @patch("direct.urllib.request.urlopen")
    def test_cache_and_bypass(self, urlopen):
        urlopen.side_effect = lambda *args, **kwargs: self.reply()
        first = direct.run_one(INSTANCE, 1, **self.options)
        second = direct.run_one(INSTANCE, 1, **self.options)
        third = direct.run_one(INSTANCE, 1, bypass_cache=True, **self.options)
        self.assertEqual(urlopen.call_count, 2)
        self.assertEqual(first["status"], "ok")
        self.assertEqual(first["plan"], {"actions": []})
        self.assertEqual(first["eval_count"], 5)
        self.assertFalse(first["cached"])
        self.assertTrue(second["cached"])
        self.assertFalse(third["cached"])
        self.assertEqual(first["generation_seconds"], second["generation_seconds"])
        self.assertGreaterEqual(second["elapsed_seconds"], 0)
        self.assertIsNotNone(second["cache_lookup_seconds"])
        self.assertEqual(len(list(self.cache.glob("*.json"))), 3)
        sent = json.loads(urlopen.call_args.args[0].data)
        self.assertEqual(sent["options"]["seed"], 1)
        self.assertEqual(sent["model"], "qwen2.5:3b")

    @patch("direct.urllib.request.urlopen")
    def test_malformed_and_timeout(self, urlopen):
        urlopen.return_value = self.reply({"response": "not json"})
        malformed = direct.run_one(INSTANCE, 1, **self.options)
        self.assertEqual(malformed["status"], "malformed_plan")
        self.assertIsNone(malformed["plan"])
        urlopen.side_effect = TimeoutError("timeout")
        timeout = direct.run_one(INSTANCE, 2, **self.options)
        self.assertEqual(timeout["status"], "timeout")
        self.assertIsNone(timeout["raw_response"])

    @patch("direct.urllib.request.urlopen")
    def test_revision_separates_cache_and_truncation_is_reported(self, urlopen):
        urlopen.return_value = self.reply({"response": '{"actions": []}', "done_reason": "length"})
        first = direct.run_one(INSTANCE, 1, model_revision="digest-a", **self.options)
        urlopen.return_value = self.reply()
        second = direct.run_one(INSTANCE, 1, model_revision="digest-b", **self.options)
        self.assertEqual(first["status"], "truncated")
        self.assertEqual(second["status"], "ok")
        self.assertNotEqual(first["cache_key"], second["cache_key"])
        self.assertEqual(urlopen.call_count, 2)

    @patch("direct.urllib.request.urlopen")
    def test_invalid_envelope_is_not_cached(self, urlopen):
        urlopen.return_value = self.reply({"error": "bad envelope"})
        first = direct.run_one(INSTANCE, 1, **self.options)
        self.assertEqual(first["status"], "error")
        self.assertEqual(list(self.cache.glob("*.json")), [])
        urlopen.return_value = self.reply()
        second = direct.run_one(INSTANCE, 1, **self.options)
        self.assertEqual(second["status"], "ok")
        self.assertEqual(urlopen.call_count, 2)

    @patch("direct.urllib.request.urlopen")
    def test_corrupt_cache_reports_error(self, urlopen):
        urlopen.return_value = self.reply()
        first = direct.run_one(INSTANCE, 1, **self.options)
        (self.cache / (first["cache_key"] + ".json")).write_text("{")
        second = direct.run_one(INSTANCE, 1, **self.options)
        self.assertEqual(second["status"], "error")
        self.assertEqual(urlopen.call_count, 1)
    @patch("direct.urllib.request.urlopen")
    def test_cli_writes_jsonl_and_refuses_overwrite(self, urlopen):
        urlopen.side_effect = lambda *args, **kwargs: self.reply()
        base = Path(self.directory.name)
        instances = base / "instances.json"
        output = base / "result.jsonl"
        instances.write_text(json.dumps([INSTANCE]), encoding="utf-8")
        args = [str(instances), "--output", str(output), "--cache-dir", str(self.cache),
                "--seeds", "1", "2"]
        direct.main(args)
        rows = [json.loads(line) for line in output.read_text().splitlines()]
        self.assertEqual([row["seed"] for row in rows], [1, 2])
        with self.assertRaises(FileExistsError):
            direct.main(args)
        self.assertEqual(len(output.read_text().splitlines()), 2)

    @patch("direct.urllib.request.urlopen")
    def test_resume_and_reject_mismatch_duplicate_and_partial(self, urlopen):
        urlopen.side_effect = lambda *args, **kwargs: self.reply()
        base = Path(self.directory.name)
        instances = base / "instances.json"
        output = base / "result.jsonl"
        instances.write_text(json.dumps(INSTANCE))
        args = [str(instances), "--output", str(output), "--cache-dir", str(self.cache),
                "--seeds", "1", "2"]
        direct.main(args)
        lines = output.read_text().splitlines(keepends=True)
        output.write_text(lines[0])
        direct.main(args + ["--resume"])
        self.assertEqual(len(output.read_text().splitlines()), 2)
        self.assertEqual(urlopen.call_count, 2)  # second row was cached
        with self.assertRaises(SystemExit):
            direct.main(args + ["--resume", "--temperature", "0.5"])
        output.write_text(lines[0] * 2)
        with self.assertRaises(SystemExit):
            direct.main(args + ["--resume"])
        output.write_text(lines[0] + '{"instance_id":')
        with self.assertRaises(SystemExit):
            direct.main(args + ["--resume"])

    def test_duplicate_input_keys_rejected(self):
        base = Path(self.directory.name)
        instances = base / "instances.json"
        instances.write_text(json.dumps([INSTANCE, INSTANCE]))
        with self.assertRaises(SystemExit):
            direct.main([str(instances), "--output", str(base / "out")])


if __name__ == "__main__":
    unittest.main()
