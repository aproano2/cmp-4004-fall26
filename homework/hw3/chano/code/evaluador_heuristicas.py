"""Evaluador seguro de heuristicas de construccion para TSP.

Una heuristica es una funcion
    prioridad(actual, candidata, dist, sin_visitar, inicio) -> float
y el tour se construye desde la ciudad `inicio` = 0 eligiendo siempre la
candidata de mayor prioridad (empates: menor indice). El vecino mas cercano es
el caso prioridad = -dist[actual][candidata].

El codigo del LLM se ejecuta en un proceso aparte con tiempo limite y despues
de un filtro de AST (sin imports peligrosos, sin open/exec/eval). Cada tour se
construye dos veces con distinto azar global; si cambia, es no determinista. Ningun fallo
se descarta: cada candidato recibe un estado.
"""
import ast
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ESTADOS = ("ok", "sin_codigo", "error_sintaxis", "rechazado", "error_ejecucion",
           "tiempo_agotado", "salida_invalida", "no_determinista")
MODULOS_PERMITIDOS = {"math", "numpy", "heapq", "itertools", "functools", "statistics"}
NOMBRES_PROHIBIDOS = {"open", "exec", "eval", "compile", "__import__", "input",
                      "globals", "locals", "vars", "getattr", "setattr", "delattr",
                      "breakpoint", "exit", "quit"}

CODIGO_NN = '''def prioridad(actual, candidata, dist, sin_visitar, inicio):
    """Nearest neighbour: prefer the closest unvisited city."""
    return -dist[actual][candidata]
'''


def instancias(n, semillas):
    out = []
    for s in semillas:
        pts = np.random.default_rng(s).uniform(0, 100, (n, 2))
        out.append(np.linalg.norm(pts[:, None] - pts[None, :], axis=-1))
    return out


ENTRENAMIENTO = instancias(30, range(101, 106))          # 5 instancias, n = 30
VALIDACION = instancias(50, range(201, 211))             # 10 instancias, n = 50 (no vistas)


def extraer_codigo(texto):
    bloques = re.findall(r"```(?:python)?\s*\n(.*?)```", texto, re.S)
    for b in bloques + [texto]:
        if "def prioridad" in b:
            return b.strip()
    return None


def revisar_ast(codigo):
    """None si pasa; si no, el motivo. Lanza SyntaxError si no compila."""
    arbol = ast.parse(codigo)
    tiene_funcion = False
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            for a in nodo.names:
                if a.name.split(".")[0] not in MODULOS_PERMITIDOS:
                    return f"import {a.name}"
        elif isinstance(nodo, ast.ImportFrom):
            if (nodo.module or "").split(".")[0] not in MODULOS_PERMITIDOS:
                return f"from {nodo.module}"
        elif isinstance(nodo, ast.Name) and nodo.id in NOMBRES_PROHIBIDOS:
            return f"uso de {nodo.id}"
        elif isinstance(nodo, ast.Attribute) and nodo.attr.startswith("__"):
            return f"atributo {nodo.attr}"
        elif isinstance(nodo, ast.FunctionDef) and nodo.name == "prioridad":
            tiene_funcion = True
    return None if tiene_funcion else "no define prioridad"


ARNES = r'''
import json, math, sys
import numpy as np
datos = json.load(open(sys.argv[1]))
ns = {}
exec(compile(datos["codigo"], "candidato", "exec"), ns)
prioridad = ns["prioridad"]
def construir(D):
    n = len(D)
    tour, sin = [0], list(range(1, n))
    while sin:
        mejor, mejor_p = None, None
        for c in sin:
            p = float(prioridad(tour[-1], c, D, list(sin), 0))
            if not math.isfinite(p):
                raise ValueError("prioridad no finita")
            if mejor_p is None or p > mejor_p:
                mejor, mejor_p = c, p
        tour.append(mejor); sin.remove(mejor)
    assert sorted(tour) == list(range(n))
    return float(sum(D[tour[i], tour[(i + 1) % n]] for i in range(n)))
largos = []
for D in datos["instancias"]:
    D = np.asarray(D)
    # Dos construcciones con distinto azar global: una heuristica que usa
    # np.random no es reproducible, y el evaluador la marca como no determinista.
    np.random.seed(0); a = construir(D)
    np.random.seed(1); b = construir(D)
    if a != b:
        raise RuntimeError("no determinista")
    largos.append(a)
print(json.dumps(largos))
'''


def evaluar(codigo, conjunto=None, timeout=30):
    """Devuelve (estado, largos o None, detalle)."""
    conjunto = ENTRENAMIENTO if conjunto is None else conjunto
    if codigo is None:
        return "sin_codigo", None, ""
    try:
        motivo = revisar_ast(codigo)
    except SyntaxError as e:
        return "error_sintaxis", None, str(e)[:200]
    if motivo:
        return "rechazado", None, motivo
    with tempfile.TemporaryDirectory() as tmp:
        ruta = Path(tmp) / "datos.json"
        ruta.write_text(json.dumps({"codigo": codigo,
                                    "instancias": [d.tolist() for d in conjunto]}))
        arnes = Path(tmp) / "arnes.py"
        arnes.write_text(ARNES)
        try:
            r = subprocess.run([sys.executable, "-I", str(arnes), str(ruta)], cwd=tmp,
                               capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return "tiempo_agotado", None, f">{timeout} s"
    if r.returncode != 0:
        ultima = (r.stderr.strip().splitlines() or [""])[-1]
        if "no determinista" in ultima:
            estado = "no_determinista"
        elif "AssertionError" in ultima or "no finita" in ultima:
            estado = "salida_invalida"
        else:
            estado = "error_ejecucion"
        return estado, None, ultima[:200]
    try:
        largos = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:
        return "salida_invalida", None, r.stdout[-200:]
    return "ok", largos, ""
