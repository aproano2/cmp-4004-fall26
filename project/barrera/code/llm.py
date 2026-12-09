"""Cached LLM client (Ollama local backend + replay-from-cache).

Every response is stored in .llm_cache/<sha256>.json keyed by
(backend, model, prompt, temperature, seed), as the course requires.
Backends:
  ollama  - http://localhost:11434 (default model qwen2.5:3b)
  replay  - cache only; raises if a prompt was never run (used to reproduce numbers)
"""
from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = Path(os.environ.get("LLM_CACHE", ROOT / ".llm_cache"))
BACKEND = os.environ.get("LLM_BACKEND", "ollama")
MODEL = os.environ.get("LLM_MODEL", "qwen2.5:3b")
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")


def _key(model, prompt, temperature, seed, system):
    # the key uses the backend that produced the data ("ollama"), so replay finds it
    blob = json.dumps(["ollama", model, system, prompt, temperature, seed], sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()


def complete(prompt: str, *, system: str = "", temperature: float = 0.7, seed: int = 0,
             model: str | None = None, max_tokens: int = 2048, timeout: int = 600) -> dict:
    """Return {"text", "tokens_in", "tokens_out", "seconds", "cached"}."""
    model = model or MODEL
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"{_key(model, prompt, temperature, seed, system)}.json"
    if path.exists():
        rec = json.loads(path.read_text(encoding="utf-8"))
        rec["cached"] = True
        return rec
    if BACKEND == "replay":
        raise KeyError(f"prompt not in cache ({path.name}); run with LLM_BACKEND=ollama")
    body = {
        "model": model,
        "prompt": prompt,
        "system": system,
        "stream": False,
        "options": {"temperature": temperature, "seed": seed, "num_predict": max_tokens},
    }
    req = urllib.request.Request(f"{OLLAMA_URL}/api/generate", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        out = json.loads(resp.read())
    rec = {
        "backend": "ollama", "model": model, "system": system, "prompt": prompt,
        "temperature": temperature, "seed": seed,
        "text": out.get("response", ""),
        "tokens_in": out.get("prompt_eval_count", 0),
        "tokens_out": out.get("eval_count", 0),
        "seconds": round(time.time() - t0, 3),
    }
    path.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
    rec["cached"] = False
    return rec
