"""The three arms. Each returns a dict row for results/*.csv.

classical : CSP solver on the structured puzzle (oracle parse; see REPORT "unfair").
llm       : the LLM reads the natural-language puzzle and writes the full grid.
hybrid    : the LLM translates the natural-language puzzle into JSON constraints,
            the CSP solver solves them, and a verifier checks the parse
            (0 solutions -> contradiction, >1 -> missing constraints) and sends
            the error back to the LLM, up to MAX_ROUNDS attempts.
Every final answer is judged by sudoku.verify against the ground-truth puzzle.
"""
from __future__ import annotations

import json
import re
import time

import llm
from solver import count_solutions, solve
from sudoku import BOX, to_natural_language, verify

MAX_ROUNDS = 3

# ---------------------------------------------------------------- classical
def run_classical(p, use_ac3=True, use_mrv=True, time_limit=60):
    t0 = time.perf_counter()
    try:
        sol, st = solve(p, use_ac3=use_ac3, use_mrv=use_mrv, time_limit=time_limit)
        status = None
    except TimeoutError:
        sol, st, status = None, None, "timeout"
    sec = time.perf_counter() - t0
    ok, why = verify(p, sol) if sol else (False, status or "no_solution")
    return {
        "correct": ok, "failure": "" if ok else why, "seconds": sec,
        "nodes": st.nodes if st else None, "revisions": st.revisions if st else None,
        "tokens_in": 0, "tokens_out": 0, "answer": json.dumps(sol),
    }


# ---------------------------------------------------------------- parsing helpers
def extract_grid(text: str, n: int):
    """Take the LAST n consecutive lines that each contain exactly n digits 1..n."""
    rows = []
    for line in text.splitlines():
        digits = re.findall(r"\d", line)
        if len(digits) == n and all(1 <= int(d) <= n for d in digits):
            rows.append([int(d) for d in digits])
        elif len(digits) > 0:
            rows.append(None)
    best = None
    for i in range(len(rows) - n + 1):
        block = rows[i:i + n]
        if all(b is not None for b in block):
            best = block
    return best


def extract_json(text: str):
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
    raw = m.group(1) if m else None
    if raw is None:
        i, j = text.find("{"), text.rfind("}")
        raw = text[i:j + 1] if i >= 0 and j > i else None
    if raw is None:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None


# ---------------------------------------------------------------- LLM arm
LLM_SYSTEM = "You are an expert puzzle solver. Follow the output format exactly."

PROMPTS = {
    "direct": (
        "{puzzle}\n\nSolve the puzzle. Reply with ONLY the completed grid: {n} lines, "
        "each with {n} digits separated by spaces. No other text."
    ),
    "cot": (
        "{puzzle}\n\nSolve the puzzle. First reason step by step about which digit must go in "
        "which cell. Then write the line FINAL GRID: followed by the completed grid, {n} lines "
        "of {n} digits separated by spaces."
    ),
}


def run_llm(p, seed, style="cot", temperature=0.7, phrasing="seen"):
    prompt = PROMPTS[style].format(puzzle=to_natural_language(p, phrasing=phrasing), n=p["n"])
    try:
        r = llm.complete(prompt, system=LLM_SYSTEM, temperature=temperature, seed=seed)
    except Exception as e:  # noqa: BLE001 - backend error is a failure category
        return {"correct": False, "failure": f"backend_error:{type(e).__name__}", "seconds": 0,
                "tokens_in": 0, "tokens_out": 0, "answer": ""}
    text = r["text"]
    if style == "cot" and "FINAL GRID" in text.upper():
        text = text[text.upper().rfind("FINAL GRID"):]
    grid = extract_grid(text, p["n"])
    ok, why = verify(p, grid) if grid else (False, "malformed")
    return {"correct": ok, "failure": "" if ok else why, "seconds": r["seconds"],
            "tokens_in": r["tokens_in"], "tokens_out": r["tokens_out"],
            "answer": json.dumps(grid)}


# ---------------------------------------------------------------- hybrid arm
PARSE_PROMPT = """{puzzle}

Do NOT solve the puzzle. Translate it into JSON with this exact schema
(rows and columns are 1-indexed, exactly as in the text):
```json
{{"n": {n},
  "givens": [[row, col, digit], ...],
  "cages": [{{"cells": [[row, col], ...], "sum": total}}, ...]}}
```
Include every filled-in cell in "givens" and every cage in "cages" ("cages": [] if none).
Reply with only the JSON block."""

FEEDBACK = {
    "bad_json": "Your reply was not valid JSON in the required schema. Reply with only the JSON block.",
    "bad_schema": "Your JSON broke the schema: {detail}. Fix it and reply with only the JSON block.",
    "unsat": ("With your constraints the puzzle has NO solution, so at least one given or cage "
              "was transcribed wrongly. Re-read the puzzle carefully and reply with the corrected JSON."),
    "ambiguous": ("With your constraints the puzzle has MORE THAN ONE solution, so some given or "
                  "cage is missing. Re-read the puzzle carefully and reply with the corrected JSON."),
}


def to_puzzle(spec, n):
    """Validate the LLM's JSON and build a solver puzzle (0-indexed). Raises ValueError."""
    if not isinstance(spec, dict):
        raise ValueError("top level is not an object")
    grid = [[0] * n for _ in range(n)]
    for g in spec.get("givens", []):
        r, c, v = (int(x) for x in g)
        if not (1 <= r <= n and 1 <= c <= n and 1 <= v <= n):
            raise ValueError(f"given {g} out of range")
        grid[r - 1][c - 1] = v
    cages, seen = [], set()
    for cg in spec.get("cages", []) or []:
        cells = [[int(r) - 1, int(c) - 1] for r, c in cg["cells"]]
        for r, c in cells:
            if not (0 <= r < n and 0 <= c < n):
                raise ValueError(f"cage cell {[r + 1, c + 1]} out of range")
            if (r, c) in seen:
                raise ValueError(f"cell {[r + 1, c + 1]} is in two cages")
            seen.add((r, c))
        cages.append({"cells": cells, "sum": int(cg["sum"])})
    return {"n": n, "box": list(BOX[n]), "grid": grid, "cages": cages}


def run_hybrid(p, seed, temperature=0.7, max_rounds=MAX_ROUNDS, check_unique=True, phrasing="seen"):
    """Returns the row plus per-round outcomes so the no-feedback ablation is round 1."""
    n = p["n"]
    base = PARSE_PROMPT.format(puzzle=to_natural_language(p, phrasing=phrasing), n=n)
    history = ""
    tin = tout = 0
    sec = 0.0
    rounds = []
    final = None
    for k in range(max_rounds):
        prompt = base + history
        try:
            r = llm.complete(prompt, system=LLM_SYSTEM, temperature=temperature, seed=seed * 100 + k)
        except Exception as e:  # noqa: BLE001
            rounds.append(f"backend_error:{type(e).__name__}")
            break
        tin += r["tokens_in"]
        tout += r["tokens_out"]
        sec += r["seconds"]
        spec = extract_json(r["text"])
        verdict, detail, sol = None, "", None
        if spec is None:
            verdict = "bad_json"
        else:
            try:
                model = to_puzzle(spec, n)
            except (ValueError, KeyError, TypeError) as e:
                verdict, detail = "bad_schema", str(e)
            else:
                t0 = time.perf_counter()
                if check_unique:
                    cnt = count_solutions(model, limit=2)
                    if cnt == 0:
                        verdict = "unsat"
                    elif cnt > 1:
                        verdict = "ambiguous"
                sol, _ = solve(model) if verdict is None else (None, None)
                if verdict is None and sol is None:
                    verdict = "unsat"
                sec += time.perf_counter() - t0
        if verdict is None:
            ok, why = verify(p, sol)
            # silent failure: the parse was self-consistent but differs from the real puzzle
            rounds.append("ok" if ok else "silent_wrong_parse")
            final = (ok, "" if ok else "silent_wrong_parse", sol)
            break
        rounds.append(verdict)
        final = (False, verdict, None)
        history = (f"\n\nYour previous answer was:\n{r['text'].strip()}\n\n"
                   + FEEDBACK[verdict].format(detail=detail))
    if final is None:
        final = (False, rounds[-1] if rounds else "no_rounds", None)
    ok, why, sol = final
    first_ok = rounds[0] == "ok" if rounds else False
    return {"correct": ok, "failure": why, "seconds": sec, "tokens_in": tin, "tokens_out": tout,
            "rounds": len(rounds), "round_log": "|".join(rounds),
            "correct_round1": first_ok, "answer": json.dumps(sol)}


# ---------------------------------------------------------------- ablation: no LLM
ORD_IDX = {w: i + 1 for i, w in enumerate(
    ["first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth"])}
CELL_RE = re.compile(
    r"r(\d)c(\d)|row (\d) col (\d)|the (\w+) cell of the (\w+) row|\((\d),(\d)\)")


def _cells(text):
    out = []
    for m in CELL_RE.finditer(text):
        g = m.groups()
        if g[0]:
            out.append([int(g[0]), int(g[1])])
        elif g[2]:
            out.append([int(g[2]), int(g[3])])
        elif g[4]:
            out.append([ORD_IDX[g[5]], ORD_IDX[g[4]]])
        else:
            out.append([int(g[6]), int(g[7])])
    return out


def regex_parse(text, n):
    """Hand-written parser for OUR generator's phrasings. Brittle by design:
    it knows the templates in sudoku.to_natural_language and nothing else."""
    spec = {"n": n, "givens": [], "cages": []}
    for line in text.splitlines():
        if line.startswith("Already filled in:"):
            for part in line[len("Already filled in:"):].strip(" .").split(";"):
                cells = _cells(part)
                digit = int(re.findall(r"(\d)\s*$", part.strip())[0])
                spec["givens"].append([*cells[0], digit])
        elif line.startswith("- "):
            total = int(re.findall(r"(\d+)\.?\s*$", line)[0])
            body = re.sub(r"(add up to|total|sum to|has sum)\s*\d+\.?\s*$", "", line)
            body = re.sub(r"^- (Cage of \d+:|A \d+-cell cage covering|The cells)", "", body)
            spec["cages"].append({"cells": _cells(body), "sum": total})
    return spec


def run_regex_hybrid(p, seed=0, phrasing="seen"):
    t0 = time.perf_counter()
    try:
        model = to_puzzle(regex_parse(to_natural_language(p, phrasing=phrasing), p["n"]), p["n"])
        sol, _ = solve(model)
        ok, why = verify(p, sol) if sol else (False, "unsat")
    except (ValueError, IndexError, KeyError) as e:
        sol, ok, why = None, False, f"parse_error:{type(e).__name__}"
    return {"correct": ok, "failure": "" if ok else why, "seconds": time.perf_counter() - t0,
            "tokens_in": 0, "tokens_out": 0, "rounds": 1, "round_log": "ok" if ok else why,
            "correct_round1": ok, "answer": json.dumps(sol)}


# ---------------------------------------------------------------- hybrid v2: clue by clue
# Pilot finding (qwen2.5:3b): asked to transcribe a whole puzzle at once, the model drops
# and invents givens and pours cage sums into "givens" (0/12). The division of labour is
# therefore moved: deterministic code only SPLITS the text into short fragments (by line
# and ";"), the LLM translates ONE fragment at a time, and the solver + verifier do the rest.
CLUE_PROMPT = """Convert ONE clue from a Sudoku puzzle description into JSON.
Rows and columns are 1-indexed. Use exactly one of these forms:
  a single filled cell      -> {{"given": [row, col, digit]}}
  a group of cells with sum -> {{"cage": {{"cells": [[row, col], ...], "sum": total}}}}
  anything else (rules)     -> {{"other": true}}

Examples (wording differs from the puzzle on purpose):
Clue: The box at line 7, place 2 shows an 8.
JSON: {{"given": [7, 2, 8]}}
Clue: Cells in row 3/column 1, row 3/column 2 and row 4/column 2 total 14.
JSON: {{"cage": {{"cells": [[3, 1], [3, 2], [4, 2]], "sum": 14}}}}
Clue: Each line must contain every digit once.
JSON: {{"other": true}}

Clue: {clue}
JSON:"""


RETRY_PROMPT = """{base}
Your previous JSON for this clue: {prev}
The checker rejected it: {problem}.
Every cell mentioned in the clue must appear, whatever style it is written in
(digits, words or ordinals: "the second cell of the third row" is [3, 2]).
Corrected JSON:"""


def split_clues(text):
    """Deterministic, format-agnostic split: lines, then ';'. Drops a leading 'label:'
    only when the label has no digits (e.g. 'Already filled in:')."""
    frags = []
    for line in text.splitlines():
        line = line.strip().lstrip("-").strip()
        m = re.match(r"^([A-Za-z ()]+):\s*(.+)$", line)
        if m and not re.search(r"\d", m.group(1)) and not m.group(1).strip().lower().startswith(("cage", "group")):
            line = m.group(2)
        for part in line.split(";"):
            part = part.strip(" .")
            if part and re.search(r"\d|\b(one|two|three|four|five|six|seven|eight|nine)\b", part, re.I):
                frags.append(part)
    return frags


def _repair_json(raw):
    """Classical repair of the two syntax slips seen in the pilot: swapped closers
    ('[9, 2, 9}]') and missing closers. Returns parsed JSON or None."""
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        pass
    out, stack = [], []
    pairs = {"{": "}", "[": "]"}
    for ch in raw:
        if ch in pairs:
            stack.append(pairs[ch])
            out.append(ch)
        elif ch in "]}":
            if stack:
                out.append(stack.pop())  # close whatever is actually open
        else:
            out.append(ch)
    out.extend(reversed(stack))
    try:
        return json.loads("".join(out))
    except json.JSONDecodeError:
        return None


def _last_json_object(text):
    """The model sometimes writes JSON, an explanation, then JSON again. Decode every
    complete object that starts at a '{' and return the LAST one with a known key."""
    dec = json.JSONDecoder()
    found, i = None, text.find("{")
    while i >= 0:
        try:
            obj, end = dec.raw_decode(text, i)
        except json.JSONDecodeError:
            i = text.find("{", i + 1)
            continue
        if isinstance(obj, dict) and ({"given", "cage", "other"} & set(obj)):
            found = obj
        i = text.find("{", end)
    return found


def _clue_item(text, n):
    i, j = text.find("{"), text.rfind("}")
    if i < 0:
        return None, "bad_json", "the answer contained no JSON object"
    obj = _last_json_object(text)
    if obj is None:  # fall back to repairing the span between the first '{' and last '}'
        obj = _repair_json(text[i:j + 1] if j > i else text[i:])
    if not isinstance(obj, dict):
        return None, "bad_json", "the answer was not valid JSON"
    try:
        if "given" in obj:
            r, c, v = (int(x) for x in obj["given"])
            if not (1 <= r <= n and 1 <= c <= n and 1 <= v <= n):
                return None, "bad_schema", f"row, column and digit must be between 1 and {n}"
            return ("given", (r, c, v)), None, ""
        if "cage" in obj:
            cells = [(int(r), int(c)) for r, c in obj["cage"]["cells"]]
            total = int(obj["cage"]["sum"])
            k = len(cells)
            if not cells or len(set(cells)) != k or k > n or any(
                    not (1 <= r <= n and 1 <= c <= n) for r, c in cells):
                return None, "bad_schema", f"cage cells must be distinct, at most {n}, inside 1..{n}"
            # a cage of k distinct digits 1..n can only sum to [1+..+k, (n-k+1)+..+n]
            lo, hi = k * (k + 1) // 2, k * (2 * n - k + 1) // 2
            if not lo <= total <= hi:
                # soft failure: keep the cage so the tiling repair can complete it
                return ("cage", (tuple(cells), total)), "bad_sum", (
                    f"a cage of {k} cell(s) can only sum to {lo}..{hi}, "
                    f"but the sum is {total}, so cells are missing or wrong")
            return ("cage", (tuple(cells), total)), None, ""
        if obj.get("other"):
            return ("other", None), None, ""
    except (TypeError, ValueError, KeyError):
        pass
    return None, "bad_schema", "the JSON does not follow any of the three forms"


def _spec(items, n, skip=None):
    spec = {"n": n, "givens": [], "cages": []}
    for i, it in enumerate(items):
        if i == skip or it is None:
            continue
        kind, val = it
        if kind == "given":
            spec["givens"].append(list(val))
        elif kind == "cage":
            spec["cages"].append({"cells": [list(c) for c in val[0]], "sum": val[1]})
    return spec


def _partition_suspects(items, n):
    """Killer cages must tile the board exactly once. Return {fragment index: message}
    for the cages touching an overlap or a hole ({} if the tiling is exact)."""
    cage_ix = [i for i, it in enumerate(items) if it and it[0] == "cage"]
    if not cage_ix:
        return {}
    owner = {}
    for i in cage_ix:
        for cell in items[i][1][0]:
            owner.setdefault(cell, []).append(i)
    msg = {}
    for cell, ix in owner.items():
        if len(ix) > 1:
            for i in ix:
                msg.setdefault(i, []).append(f"cell [{cell[0]}, {cell[1]}] is also in another cage")
    holes = [(r, c) for r in range(1, n + 1) for c in range(1, n + 1) if (r, c) not in owner]
    for r, c in holes:
        for nb in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            for i in owner.get(nb, []):
                msg.setdefault(i, []).append(
                    f"neighbouring cell [{r}, {c}] belongs to no cage; maybe this clue mentions it")
    if holes and not msg:
        msg = {i: ["some cells belong to no cage"] for i in cage_ix}
    return {i: "; ".join(dict.fromkeys(m)) for i, m in msg.items()}


def _unsat_suspects(items, n):
    """Fragments whose removal makes the model satisfiable (cheap with the CSP)."""
    sus = []
    for i, it in enumerate(items):
        if it is None or it[0] == "other":
            continue
        try:
            if count_solutions(to_puzzle(_spec(items, n, skip=i), n), limit=1) >= 1:
                sus.append(i)
        except ValueError:
            sus.append(i)
    return sus


def _sum_ok(cells, total, n):
    k = len(cells)
    return 0 < k <= n and k * (k + 1) // 2 <= total <= k * (2 * n - k + 1) // 2


def _repair_tiling(items, n, max_combos=256):
    """Classical repair (no LLM): Killer cages must tile the board. Try every way of
    giving each uncovered cell to an adjacent cage and each doubly-covered cell to one
    of its cages; accept the first repair whose cage sums are feasible and whose CSP has
    exactly ONE solution. Returns repaired items or None."""
    import itertools
    cage_ix = [i for i, it in enumerate(items) if it and it[0] == "cage"]
    if not cage_ix:
        return None
    owner = {}
    for i in cage_ix:
        for cell in items[i][1][0]:
            owner.setdefault(cell, []).append(i)
    holes = [(r, c) for r in range(1, n + 1) for c in range(1, n + 1) if (r, c) not in owner]
    overlaps = [(cell, ix) for cell, ix in owner.items() if len(ix) > 1]
    choices = []
    for r, c in holes:
        nbs = sorted({i for nb in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1))
                      for i in owner.get(nb, [])})
        if not nbs:
            return None
        choices.append([("add", (r, c), i) for i in nbs])
    for cell, ix in overlaps:
        choices.append([("keep", cell, i) for i in ix])
    if not choices:
        return None
    combos = 1
    for ch in choices:
        combos *= len(ch)
    if combos > max_combos:
        return None
    for combo in itertools.product(*choices):
        cells = {i: list(items[i][1][0]) for i in cage_ix}
        for op, cell, i in combo:
            if op == "add":
                cells[i].append(cell)
            else:
                for j in cage_ix:
                    if j != i and cell in cells[j]:
                        cells[j].remove(cell)
        new = list(items)
        for i in cage_ix:
            new[i] = ("cage", (tuple(sorted(cells[i])), items[i][1][1]))
        if not all(_sum_ok(new[i][1][0], new[i][1][1], n) for i in cage_ix):
            continue
        try:
            if count_solutions(to_puzzle(_spec(new, n), n), limit=2) == 1:
                return new
        except ValueError:
            continue
    return None


def run_hybrid_clue(p, seed, temperature=0.2, max_rounds=5, check_unique=True,
                    phrasing="seen", localize=True, repair=True):
    """Hybrid v3. Round 1: the LLM translates every fragment (temperature 0.2, plain prompt).
    The verifier then checks, in order: per-fragment schema and cage-sum bounds, the Killer
    tiling, and with the CSP whether the model has exactly one solution. Each failed check
    names suspect fragments and says what is wrong (localisation + feedback); only those are
    re-translated next round, with the checker's message, at temperature 0.7 and a new seed.
    localize=False re-translates every fragment with the plain prompt (ablation).
    repair=True lets a classical search complete the Killer tiling (holes/overlaps) and
    accepts it only if the CSP then has exactly one solution."""
    n = p["n"]
    frags = split_clues(to_natural_language(p, phrasing=phrasing))
    items = [None] * len(frags)
    prev = [""] * len(frags)
    todo = {i: "" for i in range(len(frags))}
    tin = tout = 0
    sec = 0.0
    rounds = []
    final = (False, "no_rounds", None)
    for k in range(max_rounds):
        errs = {}
        repaired = False
        for i, problem in todo.items():
            prompt = CLUE_PROMPT.format(clue=frags[i])
            if k > 0 and localize and problem:
                prompt = RETRY_PROMPT.format(base=prompt[:-len("JSON:")].rstrip(),
                                             prev=prev[i] or "(none)", problem=problem)
            try:
                r = llm.complete(prompt, temperature=temperature if k == 0 else 0.7,
                                 seed=seed * 100 + k, max_tokens=256)
            except Exception as e:  # noqa: BLE001
                errs[i] = (f"backend_error:{type(e).__name__}", "backend error")
                items[i] = None
                continue
            tin += r["tokens_in"]
            tout += r["tokens_out"]
            sec += r["seconds"]
            prev[i] = r["text"].strip()[:300]
            items[i], err, detail = _clue_item(r["text"], n)
            if err:
                errs[i] = (err, detail)
        bad = [i for i in range(len(frags)) if items[i] is None]
        bad_sum = {i: errs[i][1] for i in errs if errs[i][0] == "bad_sum" and items[i] is not None}
        t0 = time.perf_counter()
        sol = None
        suspects = {}
        if bad:
            verdict = "bad_schema" if any(errs.get(i, ("",))[0] == "bad_schema" for i in bad) else "bad_json"
            suspects = {i: errs.get(i, ("", "invalid answer"))[1] for i in bad}
        else:
            suspects = _partition_suspects(items, n)
            verdict = "bad_partition" if (suspects or bad_sum) else None
            if verdict and repair:
                fixed = _repair_tiling(items, n)
                if fixed is not None:
                    items, verdict, suspects, bad_sum = fixed, None, {}, {}
                    repaired = True
            if verdict and bad_sum:
                # an impossible sum is concrete evidence: blame those cages only
                suspects = bad_sum
            if verdict is None:
                model = to_puzzle(_spec(items, n), n)
                cnt = count_solutions(model, limit=2) if check_unique else None
                if cnt == 0 or (cnt is None and solve(model)[0] is None):
                    verdict = "unsat"
                    suspects = {i: ("with this translation the whole puzzle has no solution and this "
                                    "clue is one of the possible culprits; re-read every number")
                                for i in _unsat_suspects(items, n)}
                elif cnt is not None and cnt > 1:
                    verdict = "ambiguous"
                else:
                    sol, _ = solve(model)
        sec += time.perf_counter() - t0
        if verdict is None:
            ok, _ = verify(p, sol)
            rounds.append(("ok" if ok else "silent_wrong_parse") + ("+repair" if repaired else ""))
            final = (ok, "" if ok else "silent_wrong_parse", sol)
            break
        rounds.append(verdict)
        final = (False, verdict, None)
        if not localize or not suspects:
            suspects = {i: "" for i in range(len(frags)) if items[i] is None or items[i][0] != "other"}
        todo = suspects
    ok, why, sol = final
    return {"correct": ok, "failure": why, "seconds": sec, "tokens_in": tin, "tokens_out": tout,
            "rounds": len(rounds), "round_log": "|".join(rounds),
            "correct_round1": bool(rounds) and rounds[0].startswith("ok"), "answer": json.dumps(sol)}
