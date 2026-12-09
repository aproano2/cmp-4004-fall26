#!/usr/bin/env python3
"""Export direct-run JSONL as CSV without modifying or overwriting source data."""

import argparse
import csv
import json
from pathlib import Path


FIELDS = (
    "instance_id", "arm", "seed", "status", "error", "plan", "raw_response",
    "request", "url", "cache_key", "cached", "elapsed_seconds",
    "generation_seconds", "cache_lookup_seconds", "prompt_eval_count",
    "eval_count", "run_config_hash",
)
JSON_FIELDS = {"plan", "raw_response", "request"}


def read_rows(path):
    """Read complete direct-run rows. Keep the complete original object as JSON."""
    rows = []
    with path.open(encoding="utf-8") as source:
        for number, line in enumerate(source, 1):
            if not line.endswith("\n"):
                raise ValueError(f"line {number}: incomplete final row")
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"line {number}: invalid JSON: {exc.msg}") from exc
            if not isinstance(row, dict):
                raise ValueError(f"line {number}: expected an object")
            missing = set(FIELDS) - row.keys()
            if missing:
                raise ValueError(f"line {number}: missing fields: {', '.join(sorted(missing))}")
            if (not isinstance(row["instance_id"], str) or row["arm"] != "direct"
                    or type(row["seed"]) is not int or not isinstance(row["status"], str)
                    or not row["status"] or not isinstance(row["request"], dict)
                    or type(row["cached"]) is not bool
                    or not isinstance(row["run_config_hash"], str)):
                raise ValueError(f"line {number}: invalid direct-run metadata")
            rows.append(row)
    if not rows:
        raise ValueError("input contains no rows")
    return rows


def export(source, destination):
    """Write a new CSV file. Nested values and the full row use JSON encoding."""
    rows = read_rows(source)
    with destination.open("x", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=[*FIELDS, "row_json"])
        writer.writeheader()
        for row in rows:
            record = {field: row[field] for field in FIELDS}
            for field in JSON_FIELDS:
                record[field] = json.dumps(record[field], ensure_ascii=False)
            record["row_json"] = json.dumps(row, ensure_ascii=False)
            writer.writerow(record)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="complete direct-run JSONL file")
    parser.add_argument("output", type=Path, help="new CSV file")
    args = parser.parse_args(argv)
    try:
        export(args.input, args.output)
    except (OSError, UnicodeError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
