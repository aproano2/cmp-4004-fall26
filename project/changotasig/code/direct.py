#!/usr/bin/env python3
"""Generate logistics plans with Ollama. Validation is a separate step."""

import argparse
import hashlib
import json
import socket
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


def make_prompt(instance):
    """Describe the complete planning problem without giving a solution."""
    quote = lambda value: json.dumps(value, ensure_ascii=False)
    facts = ["The locations are " + ", ".join(map(quote, instance["locations"])) + "."]
    facts.extend(f"A road connects {quote(a)} and {quote(b)}." for a, b in instance["roads"])
    facts.extend(f"Truck {quote(name)} starts at {quote(location)}."
                 for name, location in instance["trucks"].items())
    facts.extend(f"Package {quote(name)} starts at {quote(package['origin'])} and must be delivered to {quote(package['destination'])}."
                 for name, package in instance["packages"].items())
    description = "\n".join(facts)
    return f'''Produce a plan to deliver every package to its destination.
Locations and names are case-sensitive. Roads are undirected: a truck can drive
in either direction along each listed road. Each truck starts at its listed
location. Each package starts at its origin, outside any truck. A truck can hold
at most {instance["capacity"]} packages.

Actions, in order:
- drive: the truck must be at "from" and there must be a road between "from" and "to". Afterwards it is at "to" with its cargo.
- load: the package and truck must both be at "location", the package must not already be in a truck, and the truck must have free capacity. Afterwards the package is in that truck.
- unload: the package must be in the truck and the truck must be at "location". Afterwards the package is at that location outside the truck.
The goal is for every package to be outside a truck at its destination.

Instance:
{description}

Plan carefully: track each truck, its cargo, and every package after every action.
Load a package before driving it away. When a truck is full, deliver or unload
its cargo before loading another package. Return for any packages left behind.
Before finishing, check that every listed package is at its own destination.
Return only a JSON object with an "actions" array. Each action must use exactly
one of these forms, replacing the example values with instance names:
{{"action":"drive","truck":"truck1","from":"a","to":"b"}}
{{"action":"load","truck":"truck1","package":"p1","location":"a"}}
{{"action":"unload","truck":"truck1","package":"p1","location":"b"}}
Do not include explanations or Markdown.'''


def cache_key(request):
    encoded = json.dumps(request, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()

def run_one(instance, seed, *, model, url, timeout, temperature, num_predict,
            cache_dir, bypass_cache=False, model_revision="unverified"):
    request = {"model": model, "prompt": make_prompt(instance), "stream": False,
               "options": {"seed": seed, "temperature": temperature,
                           "num_predict": num_predict}}
    key = cache_key({"url": url, "request": request, "model_revision": model_revision})
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_path = cache_dir / (key + ".json")
    start = time.monotonic()
    cached = False
    response = None
    generation_seconds = None
    lookup_seconds = None
    error = None
    status = "ok"
    plan = None
    try:
        if not bypass_cache and cache_path.exists():
            with cache_path.open(encoding="utf-8") as file:
                entry = json.load(file)
            response = entry["response"]
            generation_seconds = entry.get("generation_seconds")
            lookup_seconds = time.monotonic() - start
            cached = True
        else:
            lookup_seconds = time.monotonic() - start
            body = json.dumps(request).encode("utf-8")
            http_request = urllib.request.Request(
                url, data=body, headers={"Content-Type": "application/json"})
            generation_start = time.monotonic()
            with urllib.request.urlopen(http_request, timeout=timeout) as reply:
                response = json.load(reply)
            generation_seconds = time.monotonic() - generation_start
            if not isinstance(response, dict) or not isinstance(response.get("response"), str):
                raise ValueError("Ollama response has no response string")
            entry = {"url": url, "request": request, "response": response,
                     "model_revision": model_revision, "generation_seconds": generation_seconds}
            archive = cache_dir / (key + "-" + uuid.uuid4().hex + ".json")
            with archive.open("x", encoding="utf-8") as file:
                json.dump(entry, file, indent=2, ensure_ascii=False)
            if not bypass_cache:
                temporary = cache_dir / (key + "-" + uuid.uuid4().hex + ".tmp")
                try:
                    with temporary.open("x", encoding="utf-8") as file:
                        json.dump(entry, file, indent=2, ensure_ascii=False)
                    temporary.replace(cache_path)
                finally:
                    temporary.unlink(missing_ok=True)
        if not isinstance(response, dict) or not isinstance(response.get("response"), str):
            raise ValueError("Ollama response has no response string")
        try:
            plan = json.loads(response["response"])
            if not isinstance(plan, dict) or not isinstance(plan.get("actions"), list):
                raise ValueError('expected an object with an "actions" array')
        except (json.JSONDecodeError, ValueError) as exc:
            status, error, plan = "malformed_plan", str(exc), None
        if response.get("done_reason") == "length":
            status, error = "truncated", "generation stopped at the output token limit"
    except (TimeoutError, socket.timeout) as exc:
        status, error, plan = "timeout", str(exc), None
    except urllib.error.URLError as exc:
        status = "timeout" if isinstance(exc.reason, (TimeoutError, socket.timeout)) else "error"
        error, plan = str(exc), None
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        status, error, plan = "error", str(exc), None
    elapsed = time.monotonic() - start
    return {"instance_id": instance["id"], "arm": "direct", "seed": seed,
            "status": status, "error": error, "plan": plan,
            "raw_response": response, "request": request, "url": url,
            "cache_key": key, "cached": cached, "model_revision": model_revision,
            "elapsed_seconds": elapsed, "generation_seconds": generation_seconds,
            "cache_lookup_seconds": lookup_seconds,
            "prompt_eval_count": response.get("prompt_eval_count") if isinstance(response, dict) else None,
            "eval_count": response.get("eval_count") if isinstance(response, dict) else None}


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Generate unvalidated plans for JSON logistics instances with Ollama.",
        epilog="Example: python code/direct.py data/instances.json --output results/direct.jsonl --seeds 1 2 3. Use --bypass-cache for independent repeatability calls and a new output file for each run.")
    parser.add_argument("instances", type=Path, help="JSON instance object or array")
    parser.add_argument("--output", type=Path, required=True, help="JSONL file; created exclusively unless --resume is set")
    parser.add_argument("--resume", action="store_true", help="append missing instance/seed rows to an existing matching run")
    parser.add_argument("--model-revision", default="unverified", help="recorded model digest; use a new digest after changing model weights")
    parser.add_argument("--seeds", type=int, nargs="+", default=[0])
    parser.add_argument("--model", default="qwen2.5:3b")
    parser.add_argument("--url", default="http://127.0.0.1:11434/api/generate")
    parser.add_argument("--timeout", type=float, default=120.0, help="HTTP timeout in seconds")
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--num-predict", type=int, default=2048)
    parser.add_argument("--cache-dir", type=Path, default=ROOT / ".llm_cache")
    parser.add_argument("--bypass-cache", action="store_true", help="make fresh calls and archive each response")
    args = parser.parse_args(argv)
    if args.timeout <= 0:
        parser.error("--timeout must be positive")
    with args.instances.open(encoding="utf-8") as file:
        instances = json.load(file)
    if isinstance(instances, dict):
        instances = [instances]
    if not isinstance(instances, list):
        parser.error("instances must be an object or array")
    ids = [instance["id"] for instance in instances]
    if any(not isinstance(identifier, str) for identifier in ids) or len(set(ids)) != len(ids):
        parser.error("instance IDs must be unique strings")
    if len(set(args.seeds)) != len(args.seeds):
        parser.error("seeds must be unique")
    # Bind resume to the complete inputs, prompts and settings, not just row keys.
    config = {"instances": instances, "prompts": [make_prompt(i) for i in instances],
              "seeds": args.seeds, "model": args.model, "model_revision": args.model_revision, "url": args.url,
              "timeout": args.timeout, "temperature": args.temperature,
              "num_predict": args.num_predict, "bypass_cache": args.bypass_cache,
              "cache_dir": str(args.cache_dir.resolve())}
    fingerprint = cache_key(config)
    expected = {(identifier, seed) for identifier in ids for seed in args.seeds}
    completed = set()
    # A damaged or partial line is rejected rather than silently discarded.
    mode = "r+" if args.resume else "x"
    with args.output.open(mode, encoding="utf-8") as output:
        if args.resume:
            for line in output:
                if not line.endswith("\n"):
                    parser.error("output has an incomplete final row; inspect it before resuming")
                try:
                    row = json.loads(line)
                    key = (row["instance_id"], row["seed"])
                    if row["run_config_hash"] != fingerprint or key not in expected or key in completed:
                        raise ValueError("mismatched configuration, unexpected row, or duplicate key")
                    if row["arm"] != "direct" or "status" not in row:
                        raise ValueError("incomplete row")
                    completed.add(key)
                except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
                    parser.error(f"cannot resume: {exc}")
            output.seek(0, 2)
        for instance in instances:
            for seed in args.seeds:
                if (instance["id"], seed) in completed:
                    continue
                result = run_one(instance, seed, model=args.model, url=args.url,
                                 timeout=args.timeout, temperature=args.temperature,
                                 num_predict=args.num_predict, cache_dir=args.cache_dir,
                                 bypass_cache=args.bypass_cache, model_revision=args.model_revision)
                result["run_config_hash"] = fingerprint
                output.write(json.dumps(result, ensure_ascii=False) + "\n")
                output.flush()


if __name__ == "__main__":
    main()
