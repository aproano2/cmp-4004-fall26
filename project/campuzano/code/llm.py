"""Cliente mínimo de Ollama con la caché que exige el curso (resources/setup.md)."""
import hashlib
import json
import time
import urllib.request

from ladder import ROOT

MODEL = "qwen2.5:3b"
CACHE = ROOT / ".llm_cache"


def ask(prompt, temperature, seed, num_predict, use_cache=True):
    """-> dict(response, seconds, tokens_in, tokens_out). Un acierto de caché conserva el tiempo original."""
    key = hashlib.sha256(json.dumps(["ollama", MODEL, prompt, temperature, seed]).encode()).hexdigest()
    path = CACHE / f"{key}.json"
    if use_cache and path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    body = {"model": MODEL, "prompt": prompt, "stream": False,
            "options": {"temperature": temperature, "seed": seed, "num_predict": num_predict}}
    # 127.0.0.1 y no "localhost": en Windows este último añade ~2 s por llamada
    req = urllib.request.Request("http://127.0.0.1:11434/api/generate",json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=300) as r:
        data = json.load(r)
    out = {"prompt": prompt, "temperature": temperature, "seed": seed, "model": MODEL,
           "response": data["response"], "seconds": time.perf_counter() - t0,
           "tokens_in": data.get("prompt_eval_count", 0), "tokens_out": data.get("eval_count", 0)}
    if use_cache:
        CACHE.mkdir(exist_ok=True)
        path.write_text(json.dumps(out), encoding="utf-8")
    return out
