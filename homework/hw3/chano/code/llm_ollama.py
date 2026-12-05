"""Cliente mínimo de Ollama local con caché en disco (.llm_cache/).

La clave de caché incluye modelo, prompt, temperatura y semilla. Cada llamada
del experimento usa una semilla distinta, así que la caché sirve para reproducir
la corrida exacta y NO para hacer pasar una respuesta repetida por una nueva.
"""
import hashlib
import json
import time
from pathlib import Path

import requests

URL = "http://localhost:11434/api/generate"
MODELO = "qwen2.5:3b"
TEMPERATURA = 0.7
CACHE = Path(__file__).resolve().parents[1] / ".llm_cache"


def generar(prompt, semilla, modelo=MODELO, temperatura=TEMPERATURA, timeout=300):
    """Devuelve dict con texto, tokens_entrada, tokens_salida, tiempo_s, de_cache."""
    opciones = {"temperature": temperatura, "seed": int(semilla)}
    clave = hashlib.sha256(json.dumps([modelo, prompt, opciones], sort_keys=True)
                           .encode()).hexdigest()
    ruta = CACHE / f"{clave}.json"
    if ruta.exists():
        d = json.loads(ruta.read_text(encoding="utf-8"))
        d["de_cache"] = True
        return d
    t0 = time.perf_counter()
    # Ollama a veces responde 500 bajo carga: reintentamos la MISMA petición
    # (mismo prompt y semilla) hasta 4 veces antes de rendirnos.
    for intento in range(4):
        try:
            r = requests.post(URL, json={"model": modelo, "prompt": prompt, "stream": False,
                                         "options": opciones}, timeout=timeout)
            r.raise_for_status()
            break
        except requests.RequestException:
            if intento == 3:
                raise
            time.sleep(5 * (intento + 1))
    j = r.json()
    d = {"modelo": modelo, "opciones": opciones, "prompt": prompt,
         "texto": j["response"], "tokens_entrada": j.get("prompt_eval_count", 0),
         "tokens_salida": j.get("eval_count", 0),
         "tiempo_s": round(time.perf_counter() - t0, 3)}
    CACHE.mkdir(exist_ok=True)
    ruta.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    d["de_cache"] = False
    return d
