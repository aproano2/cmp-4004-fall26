import argparse
import csv
import hashlib
import json
from itertools import product
from pathlib import Path
from time import perf_counter
from urllib.request import Request, urlopen

import numpy as np

from swarm import SEED
from tuning import CHECKPOINTS, DIM, MAX_EVALS, TEST_SEEDS, TUNE_SEEDS, evaluate

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
CACHE = ROOT / ".llm_cache" / "tuner_final"
MODEL = "qwen2.5:3b"
SYSTEM = "You are a careful optimization researcher."
K = 9
CONFIGS = list(product([10, 20, 30, 50, 80], [0.5, 1.0, 1.5, 2.0, 2.5]))
START = CONFIGS.index((30, 1.5))


def prompt_for(history, options):
    lines = [
        f"Tune PSO for Rastrigin {DIM}D. Minimize cost, budget {MAX_EVALS}.",
        "n is swarm size; c is the personal and global attraction coefficient.",
        f"Each row shows median best costs across five seeds at {CHECKPOINTS} evaluations.",
    ]
    for idx, values in history:
        n, c = CONFIGS[idx]
        scores = ",".join(f"{value:.4g}" for value in values)
        lines.append(f"id {idx}: n={n}, c={c}, costs=[{scores}]")
    candidates = ", ".join(f"{i}=({CONFIGS[i][0]},{CONFIGS[i][1]})" for i in options)
    lines.extend([f"Unused ids mapped to (n,c): {candidates}.",
                  'Use the observed curves to pick one unused id. Reply only with '
                  'JSON {"id": <integer>, "reason": "<at most 15 words>"}.'])
    return "\n".join(lines)


def ollama_generate(prompt, options):
    raw = (f"<|im_start|>system\n{SYSTEM}<|im_end|>\n<|im_start|>user\n"
           f"{prompt}<|im_end|>\n<|im_start|>assistant\n")
    schema = {"type": "object", "required": ["id", "reason"], "additionalProperties": False,
              "properties": {"id": {"type": "integer", "enum": options},
                             "reason": {"type": "string"}}}
    data = json.dumps({"format": schema, "model": MODEL, "prompt": raw, "raw": True, "stream": False,
                       "options": {"temperature": 0, "num_ctx": 3072, "num_predict": 100}}).encode()
    request = Request("http://127.0.0.1:11434/api/generate", data=data,
                      headers={"Content-Type": "application/json"})
    start = perf_counter()
    with urlopen(request, timeout=240) as response:
        result = json.load(response)
    return {"model": MODEL, "backend": "Ollama", "response": result["response"],
            "input_tokens": result["prompt_eval_count"], "output_tokens": result["eval_count"],
            "elapsed_s": perf_counter() - start}


def ask(prompt, options, generate):
    key = hashlib.sha256(f"{MODEL}\n{SYSTEM}\n{prompt}".encode()).hexdigest()
    path = CACHE / f"{key}.json"
    if path.is_file():
        payload = json.loads(path.read_text(encoding="utf-8"))
        assert payload["prompt"] == prompt
    else:
        if generate is None:
            raise FileNotFoundError(f"Falta {path.name}. Usa --live con Ollama.")
        payload = generate(prompt, options)
        payload["prompt"] = prompt
        CACHE.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return key, payload


def proposal(text, options):
    begin, end = text.find("{"), text.find("}")
    try:
        item = json.loads(text[begin:end + 1])
        idx = item["id"]
        if type(idx) is int and idx in options:
            return idx, str(item.get("reason", ""))
    except (ValueError, TypeError, KeyError):
        pass
    return None, ""


def search(method, generate):
    other = [idx for idx in range(len(CONFIGS)) if idx != START]
    grid = [START] + [idx for idx in other if
                     CONFIGS[idx][0] in [10, 30, 80] and CONFIGS[idx][1] in [0.5, 1.5, 2.5]]
    random = [START, *np.random.default_rng(SEED + 300).permutation(other).tolist()]
    fallback = np.random.default_rng(SEED + 301).permutation(other).tolist()
    history, trials, raw = [], [], []
    for step in range(1, K + 1):
        key, reason, tin, tout, inference_s = "", "", 0, 0, 0
        source = method
        if step == 1:
            idx, source = START, "initial"
        elif method == "llm":
            seen = {idx for idx, _ in history}
            options = [idx for idx in other if idx not in seen]
            key, payload = ask(prompt_for(history, options), options, generate)
            tin, tout, inference_s = payload["input_tokens"], payload["output_tokens"], payload["elapsed_s"]
            idx, reason = proposal(payload["response"], options)
            # una salida inválida cuenta como consulta y usamos otro candidato
            if idx is None:
                idx = next(i for i in fallback if i in options)
                source = "fallback"
        else:
            idx = (grid if method == "grid" else random)[step - 1]

        n, c = CONFIGS[idx]
        rows, trace = evaluate(n, c, TUNE_SEEDS)
        history.append((idx, trace))
        trials.append([method, step, idx, n, c, trace[-1], source, tin, tout,
                       inference_s, sum(row[2] for row in rows), key, reason])
        raw.extend([method, "tune", step, idx, n, c, *row] for row in rows)
        print(f"{method} {step}/{K}: n={n}, c={c}, costo={trace[-1]:.4f} ({source})", flush=True)

    idx, trace = min(history, key=lambda item: item[1][-1])
    n, c = CONFIGS[idx]
    rows, _ = evaluate(n, c, TEST_SEEDS)
    raw.extend([method, "test", "", idx, n, c, *row] for row in rows)
    q1, med, q3 = np.percentile([row[-1] for row in rows], [25, 50, 75])
    summary = [method, n, c, trace[-1], med, q1, q3, sum(row[2] for row in rows)]
    return trials, raw, summary


def main(generate=None):
    RESULTS.mkdir(exist_ok=True)
    results = [search(method, generate) for method in ["grid", "random", "llm"]]
    specs = [
        ("tuner_configs.csv", ["method", "step", "id", "n_particles", "c1_c2", "score",
         "source", "tokens_in", "tokens_out", "llm_seconds", "pso_seconds", "cache_key", "reason"]),
        ("tuner_seed_runs.csv", ["method", "phase", "step", "id", "n_particles", "c1_c2",
         "seed", "evaluations", "pso_seconds", *[f"best_{i}" for i in CHECKPOINTS]]),
        ("tuner_test.csv", ["method", "n_particles", "c1_c2", "tune_score", "test_score",
         "q25", "q75", "pso_seconds"]),
    ]
    for i, (name, columns) in enumerate(specs):
        with (RESULTS / name).open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(columns)
            for result in results:
                if i == 2:
                    writer.writerow(result[i])
                else:
                    writer.writerows(result[i])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="pide a Ollama las respuestas que falten")
    args = parser.parse_args()
    main(ollama_generate if args.live else None)

