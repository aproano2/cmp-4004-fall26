"""Los brazos. Todos devuelven la misma fila: path, status, seconds, tokens_in, tokens_out, calls."""
import random
import re
import time

from ladder import bfs, check, neighbors
from llm import ask

MAX_STEPS = 12   # presupuesto fijo del híbrido y la ablación; no depende de la distancia real
TEMPERATURE = 0.7

PROMPTS = {
    "zero": (
        "Word ladder: change exactly ONE letter at a time; every word must be a real English "
        "4-letter word.\nStart: {start}\nGoal: {goal}\n"
        "Answer with only the ladder, words separated by ->, from start to goal."
    ),
    "few": (
        "Word ladder: change exactly ONE letter at a time; every word must be a real English "
        "4-letter word.\nExample\nStart: cold\nGoal: warm\ncold -> cord -> card -> ward -> warm\n"
        "Another example\nStart: cat\nGoal: dog\ncat -> cot -> dot -> dog\n"
        "Now solve. Answer with only the ladder.\nStart: {start}\nGoal: {goal}\n"
    ),
}

STEP_PROMPT = (
    "You are solving a word ladder. Current word: {current}. Goal word: {goal}.\n"
    "Choose the next word that gets closer to the goal. You MUST pick one from this list:\n"
    "{options}\nAnswer with only that one word."
)


def row(path, status, seconds, tin=0, tout=0, calls=0, **extra):
    return dict(path=" ".join(path), status=status, seconds=seconds,
                tokens_in=tin, tokens_out=tout, calls=calls, **extra)


def classical(start, goal, words):
    t0 = time.perf_counter()
    path, expanded = bfs(start, goal, words)
    status = check(path or [], start, goal, words)
    return row(path or [], status, time.perf_counter() - t0, expanded=expanded)


def parse(text):
    # La escalera es la primera línea que tenga una flecha; si no hay, todo el texto.
    line = next((l for l in text.splitlines() if "->" in l or "→" in l), text)
    return re.findall(r"\b[a-z]{4}\b", line.lower())


def llm_only(start, goal, words, seed, prompt="zero", use_cache=True):
    r = ask(PROMPTS[prompt].format(start=start, goal=goal), TEMPERATURE, seed, 120, use_cache)
    path = parse(r["response"])
    return row(path, check(path, start, goal, words), r["seconds"], r["tokens_in"], r["tokens_out"], 1)


def guided(start, goal, words, choose):
    """Bucle compartido por híbrido y ablación: el código ofrece solo jugadas legales y no visitadas;
    `choose` decide cuál. Todo camino con status 'ok' es válido por construcción."""
    path, bad = [start], 0
    for step in range(MAX_STEPS):
        options = [n for n in neighbors(path[-1], words) if n not in path]
        if not options:
            return path, "callejon_sin_salida", bad
        if goal in options:   # el código reconoce la meta; no se le pregunta a nadie
            return path + [goal], "ok", bad
        word = choose(path[-1], options, step)
        if word in options:
            path.append(word)
        else:
            bad += 1          # elección fuera de la lista: se rechaza y consume presupuesto
    return path, "sin_presupuesto", bad


def hybrid(start, goal, words, seed):
    stats = dict(seconds=0.0, tin=0, tout=0, calls=0)

    def choose(current, options, step):
        r = ask(STEP_PROMPT.format(current=current, goal=goal, options=", ".join(options)),
                TEMPERATURE, seed * 100 + step, 8)
        stats["seconds"] += r["seconds"]
        stats["tin"] += r["tokens_in"]
        stats["tout"] += r["tokens_out"]
        stats["calls"] += 1
        found = re.findall(r"[a-z]+", r["response"].lower())
        return found[0] if found else ""

    path, status, bad = guided(start, goal, words, choose)
    return row(path, status, stats["seconds"], stats["tin"], stats["tout"], stats["calls"], rejected=bad)


def ablation_random(start, goal, words, seed):
    """Híbrido sin el LLM: elige al azar entre las jugadas legales."""
    rng = random.Random(f"{seed}-{start}-{goal}")
    t0 = time.perf_counter()
    path, status, _ = guided(start, goal, words, lambda c, options, s: rng.choice(options))
    return row(path, status, time.perf_counter() - t0)


def ablation_hamming(start, goal, words, seed):
    """Control extra: el LLM se reemplaza por una heurística trivial (menos letras distintas a la meta)."""
    rng = random.Random(f"{seed}-{start}-{goal}")
    t0 = time.perf_counter()

    def choose(current, options, step):
        h = {o: sum(a != b for a, b in zip(o, goal)) for o in options}
        return rng.choice([o for o in options if h[o] == min(h.values())])

    path, status, _ = guided(start, goal, words, choose)
    return row(path, status, time.perf_counter() - t0)
