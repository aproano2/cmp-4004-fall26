"""Parte 3, opción A: el LLM como operador de mutación (estilo FunSearch).

Qué se evoluciona: la función de prioridad de una heurística CONSTRUCTIVA de TSP.
El esqueleto (fijo, nuestro, sólido) arma el tour así: desde la ciudad actual i
va a la ciudad no visitada j con MAYOR priority(i, j, unvisited, D, start).
Cualquier priority produce un tour válido: el esqueleto solo elige entre ciudades
no visitadas, así que el generador puede ser poco confiable y el evaluador sigue
siendo sólido (patrón LLM-Modulo de la semana 9).

Dos brazos con el MISMO esqueleto y el MISMO evaluador:
  * FunSearch: el LLM escribe el cuerpo de priority (código).
  * GA-params: un GA busca 4 pesos de una priority paramétrica fija.
Presupuesto igual = mismo número de LLAMADAS AL EVALUADOR (ver README/REPORT §6):
cada muestra del LLM gasta una unidad aunque no compile.
"""
import ast
import hashlib
import math
import queue
import re
import time
from multiprocessing import get_context

import numpy as np

# -----------------------------------------------------------------------------
# Instancias: separadas de las de la Parte 2 y separadas entre sí (train / test)
# -----------------------------------------------------------------------------
TRAIN_SPEC = [(30, 7000 + k) for k in range(8)]                 # 8 instancias de 30 ciudades
TEST_SPEC = [(n, 8000 + 100 * n + k) for n in (20, 30, 50) for k in range(10)]
EVAL_TIMEOUT_S = 30.0


def make_instance(n, seed):
    rng = np.random.default_rng(seed)
    pts = rng.uniform(0, 100, (n, 2))
    return np.linalg.norm(pts[:, None, :] - pts[None, :, :], axis=-1)


def tour_length(D, tour):
    t = np.asarray(tour)
    return float(D[t, np.roll(t, -1)].sum())


# -----------------------------------------------------------------------------
# El esqueleto
# -----------------------------------------------------------------------------

class InvalidPriority(Exception):
    pass


def build_tour(D, priority, start=0):
    n = len(D)
    unvisited = [c for c in range(n) if c != start]
    tour = [start]
    while unvisited:
        i = tour[-1]
        arr = np.array(unvisited)
        best_j, best_s = None, -math.inf
        for j in unvisited:
            s = priority(i, j, arr, D, start)
            try:
                s = float(s)
            except (TypeError, ValueError):
                raise InvalidPriority(f"priority devolvió {type(s).__name__}")
            if not math.isfinite(s):
                raise InvalidPriority("priority devolvió NaN/inf")
            if s > best_s:
                best_j, best_s = j, s
        tour.append(best_j)
        unvisited.remove(best_j)
    return tour


SEED_PROGRAM = '''def priority(i, j, unvisited, D, start):
    """Nearest neighbour: prefer the closest unvisited city."""
    return -D[i, j]
'''


def nn_priority(i, j, unvisited, D, start):
    return -D[i, j]


_NN_CACHE = {}


def nn_length(n, seed):
    key = (n, seed)
    if key not in _NN_CACHE:
        D = make_instance(n, seed)
        _NN_CACHE[key] = tour_length(D, build_tour(D, nn_priority))
    return _NN_CACHE[key]


def score_priority(priority, spec):
    """Puntaje = promedio de (largo / largo de NN). 1.0 = igual que NN; menor es mejor."""
    ratios = []
    for n, seed in spec:
        D = make_instance(n, seed)
        ratios.append(tour_length(D, build_tour(D, priority)) / nn_length(n, seed))
    return float(np.mean(ratios)), ratios


# -----------------------------------------------------------------------------
# GA-params: la priority paramétrica (mismo esqueleto, mismos datos visibles)
# -----------------------------------------------------------------------------

N_WEIGHTS = 4
W_BOUNDS = (-1.0, 1.0)


def make_param_priority(w):
    w0, w1, w2, w3 = w

    def priority(i, j, unvisited, D, start):
        rest = unvisited[unvisited != j]
        mean_rest = D[j, rest].mean() if len(rest) else 0.0
        min_rest = D[j, rest].min() if len(rest) else 0.0
        frac = 1.0 - len(unvisited) / len(D)            # progreso del tour
        return -(D[i, j] + w0 * D[j, start] * frac + w1 * D[j, start]
                 + w2 * mean_rest + w3 * min_rest)
    return priority


def ga_params(n_evals, rng, pop_size=10, sigma=0.2, pc=0.9, tournament=2, elite=1,
              log=None):
    """GA real sobre los 4 pesos; una evaluación = puntuar UNA heurística en el set
    de entrenamiento (la misma unidad que una muestra del LLM). El vector 0 (= NN)
    va en la población inicial, igual que el LLM arranca desde NN."""
    t0 = time.perf_counter()
    used = 0
    hist = []

    def evaluate(w):
        nonlocal used
        used += 1
        s, _ = score_priority(make_param_priority(w), TRAIN_SPEC)
        hist.append((used, s, time.perf_counter() - t0))
        return s

    lo, hi = W_BOUNDS
    P = [np.zeros(N_WEIGHTS)] + [rng.uniform(lo, hi, N_WEIGHTS) for _ in range(pop_size - 1)]
    P = P[:min(pop_size, n_evals)]
    F = [evaluate(w) for w in P]
    best_w, best_s = P[int(np.argmin(F))], min(F)
    while used < n_evals:
        order = np.argsort(F)
        newP = [P[k] for k in order[:elite]]
        newF = [F[k] for k in order[:elite]]
        while len(newP) < len(P) and used < n_evals:
            def pick():
                idx = rng.integers(len(P), size=tournament)
                return P[idx[np.argmin([F[k] for k in idx])]]
            a, b = pick(), pick()
            if rng.random() < pc:
                cmin, cmax = np.minimum(a, b), np.maximum(a, b)
                ext = 0.5 * (cmax - cmin)
                child = rng.uniform(cmin - ext, cmax + ext)
            else:
                child = a.copy()
            child = np.clip(child + rng.normal(0, sigma, N_WEIGHTS), lo, hi)
            s = evaluate(child)
            newP.append(child)
            newF.append(s)
            if s < best_s:
                best_w, best_s = child, s
        P, F = newP, newF
    return best_w, best_s, hist


# -----------------------------------------------------------------------------
# Sandbox para el código del LLM
# -----------------------------------------------------------------------------

FORBIDDEN_NAMES = {"open", "exec", "eval", "compile", "globals", "locals", "vars",
                   "getattr", "setattr", "delattr", "input", "breakpoint", "help",
                   "memoryview", "__import__", "exit", "quit", "dir", "type", "object"}
FORBIDDEN_ATTRS = {"load", "save", "savez", "savetxt", "loadtxt", "fromfile", "tofile",
                   "genfromtxt", "memmap", "ctypeslib", "lib", "os", "sys", "system",
                   "f2py", "testing", "distutils"}
ALLOWED_MODULES = {"numpy", "math"}
SAFE_BUILTINS = {k: __builtins__[k] if isinstance(__builtins__, dict) else getattr(__builtins__, k)
                 for k in ("abs", "min", "max", "sum", "len", "range", "float", "int",
                           "enumerate", "zip", "sorted", "list", "tuple", "round", "pow",
                           "any", "all", "map", "filter", "isinstance", "bool", "dict",
                           "set", "reversed", "ValueError", "ZeroDivisionError",
                           "Exception", "IndexError", "True", "False", "None")
                 if (k in __builtins__ if isinstance(__builtins__, dict) else hasattr(__builtins__, k))}


def _safe_import(name, globals=None, locals=None, fromlist=(), level=0):
    if name.split(".")[0] not in ALLOWED_MODULES:
        raise ImportError(f"import no permitido: {name}")
    return __import__(name, globals, locals, fromlist, level)


class Rejected(Exception):
    pass


def extract_code(text):
    """Saca la función del texto del LLM. Devuelve el bloque de código (con sus
    helpers e imports) con la versión nueva renombrada a `priority`, o None si
    no aparece ninguna función priority*."""
    blocks = re.findall(r"```(?:python|py)?[ \t]*\n(.*?)```", text, flags=re.S)
    for b in (blocks or [text]):
        defs = re.findall(r"def\s+(priority\w*)\s*\(", b)
        if defs:
            target = "priority_v2" if "priority_v2" in defs else defs[-1]
            return re.sub(rf"\b{target}\b", "priority", b)
    return None


def check_ast(code):
    """Lanza SyntaxError o Rejected. No es una frontera de seguridad real; junto con
    los builtins recortados y el proceso hijo con timeout basta para un deber."""
    tree = ast.parse(code)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            mods = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            for m in mods:
                if m.split(".")[0] not in ALLOWED_MODULES:
                    raise Rejected(f"import {m}")
        elif isinstance(node, ast.Name) and node.id in FORBIDDEN_NAMES:
            raise Rejected(f"nombre prohibido {node.id}")
        elif isinstance(node, ast.Attribute):
            if node.attr.startswith("_") or node.attr in FORBIDDEN_ATTRS:
                raise Rejected(f"atributo prohibido .{node.attr}")
        elif isinstance(node, (ast.Global, ast.Nonlocal)):
            raise Rejected("global/nonlocal")
    if not any(isinstance(n, ast.FunctionDef) and n.name == "priority" for n in tree.body):
        raise Rejected("no define priority en el nivel superior")


def compile_priority(code):
    env = {"__builtins__": dict(SAFE_BUILTINS, __import__=_safe_import),
           "np": np, "numpy": np, "math": math}
    exec(compile(code, "<llm>", "exec"), env)
    return env["priority"]


def _worker(code, spec, q):
    try:
        pr = compile_priority(code)
        s, ratios = score_priority(pr, spec)
        q.put(("ok", s, ratios, ""))
    except InvalidPriority as e:
        q.put(("invalid_output", None, None, str(e)[:300]))
    except Exception as e:                              # noqa: BLE001
        q.put(("runtime_error", None, None, f"{type(e).__name__}: {e}"[:300]))


def evaluate_code(code, spec=None, timeout=EVAL_TIMEOUT_S):
    """Clasifica y puntúa un programa. Estados posibles:
    no_code · syntax_error · rejected · runtime_error · invalid_output · timeout · ok"""
    spec = spec or TRAIN_SPEC
    t0 = time.perf_counter()
    if code is None:
        return {"status": "no_code", "score": None, "error": "", "eval_s": 0.0}
    try:
        check_ast(code)
    except SyntaxError as e:
        return {"status": "syntax_error", "score": None, "error": str(e)[:300], "eval_s": 0.0}
    except Rejected as e:
        return {"status": "rejected", "score": None, "error": str(e)[:300], "eval_s": 0.0}
    ctx = get_context("spawn")
    q = ctx.Queue()
    p = ctx.Process(target=_worker, args=(code, spec, q), daemon=True)
    p.start()
    try:
        status, score, ratios, err = q.get(timeout=timeout)
    except queue.Empty:
        status, score, ratios, err = "timeout", None, None, f">{timeout:.0f} s"
    p.join(1)
    if p.is_alive():
        p.terminate()
        p.join()
    return {"status": status, "score": score, "ratios": ratios, "error": err,
            "eval_s": round(time.perf_counter() - t0, 3)}


# -----------------------------------------------------------------------------
# El bucle FunSearch
# -----------------------------------------------------------------------------

SYSTEM = ("You are an expert in combinatorial optimization. You write short, "
          "correct Python functions. You answer with one Python code block only.")

PROMPT = """We build a Travelling Salesman tour greedily. Starting at city `start`, we repeatedly move from the current city `i` to the unvisited city `j` with the HIGHEST value of `priority(i, j, unvisited, D, start)`.

Arguments:
- i, j, start: integer city indices.
- unvisited: numpy int array with the cities not visited yet (it contains j).
- D: numpy array (n x n) of Euclidean distances, D[a, b].
The function must return one finite float. `np` (numpy) and `math` are already available; do not import anything else, do not read files.

Score = average tour length divided by the nearest-neighbour tour length, over 8 random instances with 30 cities. LOWER is better; 1.000 means the same as nearest neighbour.

{programs}
Write `priority_v2`, an improved version of `priority_v1` that should get a lower score. Use a different idea if the previous ones did not help. Output only one ```python code block containing `def priority_v2(i, j, unvisited, D, start):`."""


def format_program(code, version, score):
    code = re.sub(r"\bpriority\b", f"priority_v{version}", code.strip())
    return f"```python\n# score = {score:.4f}\n{code}\n```\n"


def funsearch_run(llm, run_id, n_samples, temperature=0.8, top_k=5, log=print):
    """Una corrida: n_samples llamadas al evaluador (la 1.ª es el programa semilla NN)."""
    rng = np.random.default_rng(10_007 * run_id + 1)
    db = []                                   # (score, code)
    records = []
    seen = set()
    t_run = time.perf_counter()
    ev = evaluate_code(SEED_PROGRAM)
    db.append((ev["score"], SEED_PROGRAM))
    seen.add(hashlib.sha1(SEED_PROGRAM.encode()).hexdigest())
    records.append({"run": run_id, "sample": 0, "status": "seed", "score": ev["score"],
                    "best_so_far": ev["score"], "tokens_in": 0, "tokens_out": 0,
                    "llm_s": 0.0, "eval_s": ev["eval_s"], "duplicate": False, "cached": False,
                    "error": "", "code_sha1": hashlib.sha1(SEED_PROGRAM.encode()).hexdigest()[:12],
                    "elapsed_s": round(time.perf_counter() - t_run, 2)})
    for k in range(1, n_samples):
        db.sort(key=lambda t: t[0])
        best = db[0]
        pool = db[1:top_k] if len(db) > 1 else db
        other = pool[int(rng.integers(len(pool)))]
        v0, v1 = sorted([other, best], key=lambda t: -t[0])    # v1 = el mejor
        programs = format_program(v0[1], 0, v0[0]) + "\n" + format_program(v1[1], 1, v1[0])
        messages = [{"role": "system", "content": SYSTEM},
                    {"role": "user", "content": PROMPT.format(programs=programs)}]
        resp = llm.chat(messages, temperature=temperature, seed=run_id * 1000 + k)
        code = extract_code(resp["text"]) if resp["status"] == "ok" else None
        status_llm = resp["status"]
        if status_llm != "ok":
            ev = {"status": f"llm_{status_llm}", "score": None, "error": "", "eval_s": 0.0}
        else:
            ev = evaluate_code(code)
        sha = hashlib.sha1((code or "").encode()).hexdigest()
        dup = sha in seen
        seen.add(sha)
        if ev["status"] == "ok":
            db.append((ev["score"], code))
        cur_best = min(s for s, _ in db)
        records.append({"run": run_id, "sample": k, "status": ev["status"], "score": ev["score"],
                        "best_so_far": cur_best, "tokens_in": resp.get("tokens_in"),
                        "tokens_out": resp.get("tokens_out"),
                        "llm_s": resp.get("latency_s"), "eval_s": ev["eval_s"],
                        "duplicate": dup, "cached": resp.get("cached", False),
                        "error": (ev.get("error") or "").replace("\n", " ")[:200],
                        "code_sha1": sha[:12],
                        "elapsed_s": round(time.perf_counter() - t_run, 2)})
        sc = f"{ev['score']:.4f}" if ev["score"] is not None else "  -   "
        log(f"  run {run_id} muestra {k:3d}/{n_samples - 1}: {ev['status']:<14} {sc}  "
            f"mejor {cur_best:.4f}")
    db.sort(key=lambda t: t[0])
    return records, db
