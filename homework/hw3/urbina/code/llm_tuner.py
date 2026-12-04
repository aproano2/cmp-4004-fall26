import argparse
import csv
import json
import os
import re
import sys
from pathlib import Path

import numpy as np

H3 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(H3))

from aicourse.llm import LLM  # noqa: E402
from swarm import SEED  # noqa: E402
from tuning import (CHECKPOINTS, C_RANGE, DIM, MAX_EVALS, N_RANGE, TEST_SEEDS,  # noqa: E402
                    TUNE_SEEDS, clip_config, evaluate)

K = 9
START = (30, 1.5)
GRID = [(n, c) for n in (10, 30, 80) for c in (0.5, 1.5, 2.5)]
RANDOM_REPS = 10
RESULTS = H3 / "results"
COLUMNS = ["method", "rep", "step", "n_particles", "c1_c2", "score", "source",
           "tokens_in", "tokens_out", "llm_seconds", "cached", "razon", "raw"]


def history_text(history):
    lines = []
    for k, h in enumerate(history, 1):
        cps = ", ".join(f"{e}: {v:.2f}" for e, v in zip(CHECKPOINTS, h["checkpoints"]))
        lines.append(f"{k}. n={h['n']}, c1=c2={h['c']} -> costo final {h['score']:.3f} "
                     f"(mejor costo por evaluaciones: {cps})")
    return "\n".join(lines)


def prompt_for(history):
    return f"""Estás ajustando los hiperparámetros de PSO (optimización por enjambre de partículas).
Problema: minimizar la función Rastrigin en {DIM} dimensiones, dominio [-5.12, 5.12]. El mínimo global es 0.
Presupuesto fijo: {MAX_EVALS} evaluaciones de la función por corrida. Inercia decreciente de 0.9 a 0.4.
Cada configuración se mide como la mediana del costo final en {len(TUNE_SEEDS)} semillas. Menor es mejor.

Parámetros que puedes cambiar:
- n: número de partículas, entero entre {N_RANGE[0]} y {N_RANGE[1]}. Más partículas = menos iteraciones con el mismo presupuesto.
- c: coeficiente cognitivo y social (c1 = c2 = c), decimal entre {C_RANGE[0]} y {C_RANGE[1]}.

Configuraciones probadas hasta ahora, con su historial de convergencia:
{history_text(history)}

Propón UNA configuración nueva que no esté en la lista y que creas que dará menor costo final.
Responde solo con JSON de esta forma:
{{"n": <entero>, "c": <decimal>, "razon": "<una oración>"}}"""


def parse(text):
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        return None
    try:
        d = json.loads(m.group(0))
        return float(d["n"]), float(d["c"]), str(d.get("razon", ""))
    except (ValueError, KeyError, TypeError):
        return None


def row(method, rep, step, n, c, source, **kw):
    ev = evaluate(n, c)
    r = {k: "" for k in COLUMNS}
    r.update(method=method, rep=rep, step=step, n_particles=n, c1_c2=c,
             score=f"{ev['score']:.6f}", source=source)
    r.update({k: v for k, v in kw.items()})
    return r


def run_grid():
    return [row("grid", 0, k, n, c, "grid") for k, (n, c) in enumerate(GRID, 1)]


def run_random():
    rows = []
    for rep in range(RANDOM_REPS):
        rng = np.random.default_rng(SEED + 100 + rep)
        for k in range(1, K + 1):
            n, c = clip_config(rng.integers(N_RANGE[0], N_RANGE[1] + 1),
                               rng.uniform(*C_RANGE))
            rows.append(row("random", rep, k, n, c, "random"))
    return rows


def run_llm(llm):
    rows = [row("llm", 0, 1, *START, "inicio")]
    history = [dict(n=START[0], c=START[1], **evaluate(*START))]
    fallback = np.random.default_rng(SEED + 999)
    for k in range(2, K + 1):
        r = llm.complete(prompt_for(history))
        parsed = parse(r.text) if not r.error else None
        if parsed is None:
            n, c = clip_config(fallback.integers(N_RANGE[0], N_RANGE[1] + 1),
                               fallback.uniform(*C_RANGE))
            source, razon = "fallo_respaldo_aleatorio", ""
        else:
            n, c = clip_config(parsed[0], parsed[1])
            razon = parsed[2]
            source = "llm" if (n, c) == (int(round(parsed[0])), round(parsed[1], 2)) else "llm_recortado"
            if any(h["n"] == n and h["c"] == c for h in history):
                source += "_repetido"
        meta = r.meta or {}
        rows.append(row("llm", 0, k, n, c, source,
                        tokens_in=meta.get("prompt_eval_count", ""),
                        tokens_out=meta.get("eval_count", ""),
                        llm_seconds=f"{meta.get('total_duration', 0) / 1e9:.3f}" if meta.get("total_duration") else "",
                        cached=int(r.cached), razon=razon, raw=(r.text or r.error or "")[:300]))
        history.append(dict(n=n, c=c, **evaluate(n, c)))
        print(f"[{k}/{K}] n={n} c={c} -> {history[-1]['score']:.3f} ({source})", flush=True)
    return rows


def test_rows(rows):
    out = []
    groups = {}
    for r in rows:
        groups.setdefault((r["method"], r["rep"]), []).append(r)
    for (method, rep), rs in groups.items():
        best = min(rs, key=lambda r: float(r["score"]))
        n, c = int(best["n_particles"]), float(best["c1_c2"])
        ev = evaluate(n, c, TEST_SEEDS)
        out.append({"method": method, "rep": rep, "n_particles": n, "c1_c2": c,
                    "tune_score": best["score"], "test_score": f"{ev['score']:.6f}"})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", default="ollama")
    ap.add_argument("--model", default="qwen2.5:3b")
    args = ap.parse_args()

    os.environ.setdefault("AICOURSE_NUM_CTX", "8192")
    cache = H3 / ".llm_cache" if args.backend != "echo" else H3 / ".llm_cache_echo"
    llm = LLM(backend=args.backend, model=args.model, cache_dir=str(cache),
              temperature=0.0, seed=0, timeout=900)

    rows = run_grid() + run_random() + run_llm(llm)
    RESULTS.mkdir(exist_ok=True)
    suffix = "" if args.backend != "echo" else "_echo"
    with (RESULTS / f"tuner_configs{suffix}.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    tests = test_rows(rows)
    with (RESULTS / f"tuner_test{suffix}.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(tests[0]))
        w.writeheader()
        w.writerows(tests)
    print(f"Llamadas reales al modelo: {llm.calls_made}")


if __name__ == "__main__":
    main()
