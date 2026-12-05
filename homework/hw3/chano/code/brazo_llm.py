"""Brazo LLM, opcion A (estilo FunSearch), contra un GA sobre parametros numericos.

Que se compara
  * funsearch_llm: qwen2.5:3b propone CODIGO de la funcion `prioridad` de una
    heuristica de construccion para TSP. Nuestro evaluador (proceso aislado) la
    puntua; las dos mejores hasta el momento van en el prompt de la ronda
    siguiente. El programa inicial es el vecino mas cercano.
  * ga_parametrico: el GA de Andretty (alg_ga.ga, defaults salvo pop=5) busca los
    3 pesos de una heuristica parametrica que contiene al vecino mas cercano.
  * aleatoria_parametrica: los mismos 3 pesos muestreados al azar.

Presupuesto igual (nuestra definicion): CANDIDATOS = 40 heuristicas evaluadas por
corrida en los tres brazos, con el mismo evaluador y las mismas 5 instancias de
entrenamiento. En el LLM el candidato 0 es el vecino mas cercano y los otros 39
salen de 39 llamadas al modelo. Tokens y tiempo del LLM se reportan aparte.

Uso: python brazo_llm.py [--semillas 10] [--paralelo 2]
"""
import argparse
import csv
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

import evaluador_heuristicas as ev
import llm_ollama
from alg_ga import ga
from budget import Budget
from problemas import todos_los_problemas

RAIZ = Path(__file__).resolve().parents[1]
RES = RAIZ / "results"
CANDIDATOS = 40
POR_RONDA = 5
TOP = 2

PROMPT = """You are helping to design a heuristic for the Travelling Salesman Problem (TSP).
A tour is built greedily: it starts at city `inicio`, and at every step we call
prioridad(actual, candidata, dist, sin_visitar, inicio) for every unvisited city
`candidata` and move to the one with the HIGHEST score.
- `actual` is the current city (int), `inicio` is the start city (int).
- `dist` is a numpy n x n matrix of Euclidean distances.
- `sin_visitar` is the list of unvisited cities (it includes `candidata`).
The tour finally returns to `inicio`. Shorter tours are better.

These are the best versions found so far, with their mean tour length on our
training instances (lower is better):

{programas}

Write a NEW version of `prioridad` that you expect to produce SHORTER tours than
all versions above. Rules: keep exactly the same signature; you may only import
math or numpy; it is called about n*n times, so keep it fast; return a float.
Reply with a single Python code block and nothing else."""


def codigo_parametrico(w):
    w1, w2, w3 = (float(v) for v in w)
    return f'''def prioridad(actual, candidata, dist, sin_visitar, inicio):
    n = len(dist)
    r = 1 - len(sin_visitar) / (n - 1)
    otros = [c for c in sin_visitar if c != candidata]
    media = sum(dist[candidata][c] for c in otros) / len(otros) if otros else 0.0
    minimo = min((dist[candidata][c] for c in otros), default=0.0)
    return -(dist[actual][candidata] + ({w1!r}) * dist[candidata][inicio] * r
             + ({w2!r}) * media + ({w3!r}) * minimo)
'''


def puntaje(largos):
    return float(np.mean(largos)) if largos else float("inf")


def bloque(programas):
    return "\n\n".join(f"# version {chr(65 + k)}: mean tour length {s:.2f}\n{c.strip()}"
                       for k, (s, c) in enumerate(programas))


def correr_funsearch(semilla, registro):
    programas = []                                   # (puntaje, codigo) validos
    estado, largos, det = ev.evaluar(ev.CODIGO_NN)
    programas.append((puntaje(largos), ev.CODIGO_NN))
    curva = [programas[0][0]]
    registro.append(dict(semilla=semilla, llamada=0, ronda=0, estado=estado, detalle="semilla_nn",
                         puntaje=programas[0][0], tokens_entrada=0, tokens_salida=0,
                         tiempo_s=0.0, de_cache=False, codigo=ev.CODIGO_NN, respuesta=""))
    for k in range(1, CANDIDATOS):
        ronda = (k - 1) // POR_RONDA + 1
        if (k - 1) % POR_RONDA == 0:                 # el prompt se fija al inicio de la ronda
            mejores = sorted(programas, key=lambda t: t[0])[:TOP]
            prompt = PROMPT.format(programas=bloque(mejores))
        try:
            r = llm_ollama.generar(prompt, semilla=semilla * 1000 + k)
            codigo = ev.extraer_codigo(r["texto"])
            estado, largos, det = ev.evaluar(codigo)
        except Exception as e:                       # Ollama falló aun tras reintentos
            r = dict(texto="", tokens_entrada=0, tokens_salida=0, tiempo_s=0.0, de_cache=False)
            codigo, estado, largos, det = None, "error_llm", None, repr(e)[:200]
        s = puntaje(largos) if estado == "ok" else float("inf")
        if estado == "ok":
            programas.append((s, codigo))
        curva.append(min(curva[-1], s))
        registro.append(dict(semilla=semilla, llamada=k, ronda=ronda, estado=estado, detalle=det,
                             puntaje=s, tokens_entrada=r["tokens_entrada"],
                             tokens_salida=r["tokens_salida"], tiempo_s=r["tiempo_s"],
                             de_cache=r["de_cache"], codigo=codigo or "", respuesta=r["texto"]))
    mejor = min(programas, key=lambda t: t[0])
    return mejor, curva


def correr_parametrico(semilla, con_ga):
    curva, cache = [], {}

    def f(w):
        codigo = codigo_parametrico(w)
        estado, largos, _ = ev.evaluar(codigo)
        assert estado == "ok", estado
        cache[codigo] = puntaje(largos)
        return cache[codigo]

    b = Budget(f, CANDIDATOS)
    rng = np.random.default_rng(semilla)
    if con_ga:
        prob = type("P", (), dict(nombre="pesos", tipo="continuo", tamano=3, bounds=(-1.0, 1.0)))
        w = ga(b, prob, rng, pop=5)
    else:
        mejor_w, mejor_s = None, float("inf")
        while not b.exhausted():
            x = rng.uniform(-1, 1, 3)
            s = b(x)
            if s < mejor_s:
                mejor_w, mejor_s = x, s
        w = mejor_w
    codigo = codigo_parametrico(w)
    return (cache[codigo], codigo), list(b.trace)


def prueba(codigo):
    """Largo medio en validacion (10 instancias n=50 no vistas) y en las 3 del benchmark."""
    _, val, _ = ev.evaluar(codigo, ev.VALIDACION, timeout=120)
    bench = [p.dist for p in todos_los_problemas() if p.tipo == "tsp"]
    _, b, _ = ev.evaluar(codigo, bench, timeout=120)
    return puntaje(val), b


def una_semilla(semilla):
    registro, filas, curvas = [], [], []
    brazos = {"funsearch_llm": lambda: correr_funsearch(semilla, registro),
              "ga_parametrico": lambda: correr_parametrico(semilla, True),
              "aleatoria_parametrica": lambda: correr_parametrico(semilla, False)}
    for brazo, fn in brazos.items():
        (s, codigo), curva = fn()
        val, bench = prueba(codigo)
        filas.append(dict(brazo=brazo, semilla=semilla, candidatos=len(curva),
                          entrenamiento=s, validacion=val, tsp20=bench[0], tsp30=bench[1],
                          tsp50=bench[2], hash=hashlib.sha1(codigo.encode()).hexdigest()[:10],
                          codigo=codigo))
        curvas += [dict(brazo=brazo, semilla=semilla, candidato=i + 1, mejor_hasta_ahora=v)
                   for i, v in enumerate(curva)]
    print(f"semilla {semilla} lista", flush=True)
    return registro, filas, curvas


def escribir(nombre, filas, campos):
    with open(RES / nombre, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campos, extrasaction="ignore")
        w.writeheader()
        w.writerows(filas)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--semillas", type=int, default=10)
    ap.add_argument("--paralelo", type=int, default=2)
    a = ap.parse_args()
    with ThreadPoolExecutor(a.paralelo) as ex:
        resultados = list(ex.map(una_semilla, range(a.semillas)))
    registro = [r for res in resultados for r in res[0]]
    filas = [r for res in resultados for r in res[1]]
    curvas = [r for res in resultados for r in res[2]]
    # Referencia sin busqueda: vecino mas cercano puro.
    val, bench = prueba(ev.CODIGO_NN)
    _, tr, _ = ev.evaluar(ev.CODIGO_NN)
    filas.append(dict(brazo="vecino_cercano", semilla="-", candidatos=0, entrenamiento=puntaje(tr),
                      validacion=val, tsp20=bench[0], tsp30=bench[1], tsp50=bench[2],
                      hash=hashlib.sha1(ev.CODIGO_NN.encode()).hexdigest()[:10],
                      codigo=ev.CODIGO_NN))
    RES.mkdir(exist_ok=True)
    escribir("llm_candidatos.csv", registro, ["semilla", "llamada", "ronda", "estado", "detalle",
             "puntaje", "tokens_entrada", "tokens_salida", "tiempo_s", "de_cache"])
    with open(RES / "llm_candidatos.jsonl", "w", encoding="utf-8") as f:
        for r in registro:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    costos = [dict(semilla=r["semilla"], ronda=r["ronda"], llamada=r["llamada"], estado=r["estado"],
                   tokens=r["tokens_entrada"] + r["tokens_salida"], tiempo_s=r["tiempo_s"])
              for r in registro if r["llamada"] > 0]
    escribir("llm_costos.csv", costos, ["semilla", "ronda", "llamada", "estado", "tokens", "tiempo_s"])
    escribir("llm_comparacion.csv", filas, ["brazo", "semilla", "candidatos", "entrenamiento",
             "validacion", "tsp20", "tsp30", "tsp50", "hash"])
    with open(RES / "llm_mejores_programas.jsonl", "w", encoding="utf-8") as f:
        for r in filas:
            f.write(json.dumps({k: r[k] for k in ("brazo", "semilla", "entrenamiento",
                                                   "validacion", "codigo")}, ensure_ascii=False) + "\n")
    escribir("llm_curvas.csv", curvas, ["brazo", "semilla", "candidato", "mejor_hasta_ahora"])
    print("listo")


if __name__ == "__main__":
    main()
