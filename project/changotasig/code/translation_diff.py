"""Compara un problema PDDL escrito por el LLM con el de referencia (to_pddl.py).

Solo se usa para el análisis de fallos: el híbrido no tiene acceso a la referencia.
Las diferencias se agrupan por sección (objects, init, goal) y por predicado, p. ej.
'init:road:missing' = faltan hechos (road x y) que la referencia sí tiene.
"""
import re
from collections import Counter

from to_pddl import problem_pddl

FACT = re.compile(r'\(\s*([^\s()]+)((?:\s+[^\s()]+)*)\s*\)')


def section(text, name):
    """Texto de la sección (:name ...) con paréntesis balanceados, o None."""
    start = text.find('(:' + name)
    if start < 0:
        return None
    depth = 0
    for i in range(start, len(text)):
        depth += {'(': 1, ')': -1}.get(text[i], 0)
        if depth == 0:
            return text[start + len(name) + 2:i]
    return text[start + len(name) + 2:]


def facts(text):
    """Conjunto de átomos (predicado, args...) en minúsculas; ignora and/not."""
    if text is None:
        return None
    out = set()
    for pred, args in FACT.findall(text.lower()):
        if pred in ('and', 'not', 'or'):
            continue
        out.add((pred, *args.split()))
    return out


def objects(text):
    """Diccionario objeto -> tipo a partir de la sección :objects."""
    if text is None:
        return None
    tokens, out, pending = text.lower().split(), {}, []
    i = 0
    while i < len(tokens):
        if tokens[i] == '-' and i + 1 < len(tokens):
            for name in pending:
                out[name] = tokens[i + 1]
            pending, i = [], i + 2
        else:
            pending.append(tokens[i])
            i += 1
    for name in pending:
        out[name] = 'object'
    return out


def lint(pddl):
    """Problemas detectables SOLO con el PDDL y los invariantes del dominio.

    No usa la instancia ni la referencia, así que el híbrido sí puede usarlo:
    las rutas son no dirigidas, los niveles forman una cadena n0..nC, cada camión
    empieza vacío en un lugar, cada paquete tiene un origen y un destino.
    Devuelve una lista de frases en inglés para el mensaje de reparación.
    """
    text = (pddl or '').lower()
    issues = []
    obj = objects(section(text, 'objects')) or {}
    init, goal = facts(section(text, 'init')) or set(), facts(section(text, 'goal')) or set()
    if re.search(r'\(\s*not\b', text):
        issues.append('the file uses not; list only positive facts')
    of = lambda kind: sorted(n for n, k in obj.items() if k == kind)
    roads = {f[1:] for f in init if f[0] == 'road' and len(f) == 3}
    for a, b in sorted(roads):
        if (b, a) not in roads:
            issues.append(f'(road {a} {b}) is present but (road {b} {a}) is missing')
    levels = of('level')
    expected_next = {('next', f'n{i}', f'n{i + 1}') for i in range(len(levels) - 1)}
    nexts = {f for f in init if f[0] == 'next'}
    if levels != sorted(f'n{i}' for i in range(len(levels))):
        issues.append(f'the levels should be n0 ... nC, but they are {levels}')
    for fact in sorted(expected_next - nexts):
        issues.append(f'({" ".join(fact)}) is missing')
    for fact in sorted(nexts - expected_next):
        issues.append(f'({" ".join(fact)}) does not match the declared levels')
    for t in of('truck'):
        if sum(f[0] == 'truck-at' and f[1] == t for f in init) != 1:
            issues.append(f'truck {t} needs exactly one truck-at fact')
        if ('load-level', t, 'n0') not in init:
            issues.append(f'(load-level {t} n0) is missing')
    for p in of('package'):
        if sum(f[0] == 'pkg-at' and f[1] == p for f in init) != 1:
            issues.append(f'package {p} needs exactly one pkg-at fact in init')
        if sum(f[0] == 'pkg-at' and f[1] == p for f in goal) != 1:
            issues.append(f'package {p} needs exactly one pkg-at fact in the goal')
    names = set(obj)
    for fact in sorted(init | goal):
        unknown = [a for a in fact[1:] if a not in names]
        if unknown:
            issues.append(f'({" ".join(fact)}) uses undeclared objects {unknown}')
    return issues


def diff(instance, llm_pddl):
    """Counter de categorías de discrepancia; vacío si la traducción es idéntica."""
    reference = problem_pddl(instance).lower()
    llm = (llm_pddl or '').lower()
    out = Counter()
    ref_obj, llm_obj = objects(section(reference, 'objects')), objects(section(llm, 'objects'))
    if llm_obj is None:
        out['objects:section_missing'] += 1
    else:
        for name, kind in ref_obj.items():
            if name not in llm_obj:
                out[f'objects:{kind}:missing'] += 1
            elif llm_obj[name] != kind:
                out[f'objects:{kind}:wrong_type'] += 1
        for name, kind in llm_obj.items():
            if name not in ref_obj:
                out[f'objects:{kind}:extra'] += 1
    for name in ('init', 'goal'):
        ref, got = facts(section(reference, name)), facts(section(llm, name))
        if got is None:
            out[f'{name}:section_missing'] += 1
            continue
        for fact in ref - got:
            out[f'{name}:{fact[0]}:missing'] += 1
        for fact in got - ref:
            out[f'{name}:{fact[0]}:extra'] += 1
    if 'not' in re.findall(r'\(\s*([^\s()]+)', section(llm, 'goal') or ''):
        out['goal:negation'] += 1
    return out
