#!/usr/bin/env python3
"""Enfoque híbrido: el LLM traduce la instancia a un problema PDDL y BFS lo resuelve.

División del trabajo:
  1. LLM (qwen2.5:3b vía Ollama): recibe la misma descripción de la instancia que
     el enfoque directo y escribe SOLO el problema PDDL. El dominio es fijo
     (data/pddl/domain.pddl). El LLM no planifica.
  2. Solver (BFS propio de classical_pddl.py): lee el PDDL y busca un plan óptimo
     para ese modelo.
  3. Verificador (evaluate_plan de evaluate_direct.py): simula el plan sobre la
     instancia JSON original. Resolver el PDDL generado no garantiza que la
     traducción sea fiel; este paso es el que lo comprueba.
  4. Reparación: si el PDDL no se puede leer, si el planificador demuestra que no
     tiene plan o si el verificador rechaza el plan, se le devuelve el error al LLM
     y se le pide otra traducción (hasta --max-attempts intentos en total).

Si ningún intento produce un plan verificado, el híbrido no responde (status
distinto de 'ok'): es un fallo detectable, no una respuesta incorrecta.

Cada intento queda registrado para poder calcular las ablaciones sin volver a
llamar al LLM (code/hybrid_ablation.py).

Uso, desde project/naranjo/:
    python code/hybrid.py data/instances.json --output results/hybrid.jsonl --seeds 1 2 3 --model-revision 357c53fb659c
"""
import argparse
import json
import platform
import re
import socket
import tempfile
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

from classical_pddl import DEFAULT_DOMAIN, solve
from direct import cache_key
from evaluate_direct import evaluate_plan
from translation_diff import lint

ROOT = Path(__file__).resolve().parent.parent
PROMPT_VERSION = 'v5'

# Ejemplo de formato con una instancia inventada que no está en ningún conjunto:
# otros nombres, capacidad 1 y un solo camión, para que no se pueda copiar.
EXAMPLE_DESCRIPTION = '''The locations are "x", "y", "z".
A road connects "x" and "y".
A road connects "y" and "z".
Truck "tx" starts at "z".
Package "px" starts at "x" and must be delivered to "y".
Each truck can hold at most 1 packages.'''

EXAMPLE_PDDL = '''(define (problem example)
  (:domain logistics-capacity)
  (:objects
    tx - truck
    px - package
    x y z - location
    n0 n1 - level
  )
  (:init
    (road x y)
    (road y x)
    (road y z)
    (road z y)
    (next n0 n1)
    (truck-at tx z)
    (load-level tx n0)
    (pkg-at px x)
  )
  (:goal (and
    (pkg-at px y)
  ))
)'''


def describe(instance):
    """Los mismos hechos y frases que el prompt directo; la capacidad, que el directo
    da en sus reglas, se añade al final como un hecho más."""
    quote = lambda value: json.dumps(value, ensure_ascii=False)
    facts = ["The locations are " + ", ".join(map(quote, instance["locations"])) + "."]
    facts.extend(f"A road connects {quote(a)} and {quote(b)}." for a, b in instance["roads"])
    facts.extend(f"Truck {quote(name)} starts at {quote(location)}."
                 for name, location in instance["trucks"].items())
    facts.extend(f"Package {quote(name)} starts at {quote(package['origin'])} and must be delivered to {quote(package['destination'])}."
                 for name, package in instance["packages"].items())
    facts.append(f"Each truck can hold at most {instance['capacity']} packages.")
    return "\n".join(facts)


def strip_comments(pddl_text):
    lines = [line.split(';', 1)[0].rstrip() for line in pddl_text.splitlines()]
    return '\n'.join(line for line in lines if line.strip())


# Historia del prompt (pruebas en results/hybrid-dev-v*.jsonl, instancias de desarrollo):
#   v1: solo reglas. El modelo inventaba nombres, omitía niveles y ponía not en la meta.
#   v2: + ejemplo de formato con una instancia inventada. Seguía poniendo not en la meta.
#   v3: + dominio sin comentarios ("fuera de todo camión" inducía el not) y reglas de meta
#       y niveles. Ya se lee el PDDL, pero cada ruta aparece en un solo sentido.
#   v4: + una línea por ruta con los dos sentidos. Aparece not en el estado inicial.
#   v5: + prohibición de not en todo el archivo.
FEATURES = {
    'v1': set(),
    'v2': {'example'},
    'v3': {'example', 'no_comments', 'goal_rules'},
    'v4': {'example', 'no_comments', 'goal_rules', 'road_pairs'},
    'v5': {'example', 'no_comments', 'goal_rules', 'road_pairs', 'no_not'},
}


def make_prompt(instance, domain_text, version=PROMPT_VERSION):
    if version not in FEATURES:
        raise ValueError(f'unknown prompt version {version!r}')
    features = FEATURES[version]
    if 'no_comments' in features:
        domain_text = strip_comments(domain_text)
    rules = '''Write the PDDL problem file for the logistics instance below, using the domain given.
Do not solve the problem and do not write a plan: only translate the instance.

Domain:
{domain}

How to write the problem:
- Use exactly the names in the description, without quotes or prefixes.
- Objects: every truck "- truck", every package "- package", every location "- location",
  and the load levels n0, n1, ..., nC "- level", where C is the truck capacity.
- Init: for every road between X and Y write both (road X Y) and (road Y X).
  Write (next n0 n1), (next n1 n2), ... up to nC.
  For every truck write (truck-at TRUCK START) and (load-level TRUCK n0).
  For every package write (pkg-at PACKAGE ORIGIN).
- Goal: (and ...) with (pkg-at PACKAGE DESTINATION) for every package.
'''.format(domain=domain_text.strip())
    if 'goal_rules' in features:
        rules += '''- The goal contains only pkg-at facts, one per package. Never use not, variables,
  "_" or any predicate that is not in the domain.
- Count the levels: with capacity C there are C + 1 levels (n0 to nC) and C next facts.
'''
    example_pddl = EXAMPLE_PDDL
    if 'road_pairs' in features:
        rules += '''- Roads: write exactly one line for each sentence "A road connects X and Y",
  and put both directions on that line: (road X Y) (road Y X)
'''
        example_pddl = EXAMPLE_PDDL.replace('(road x y)\n    (road y x)', '(road x y) (road y x)') \
                                   .replace('(road y z)\n    (road z y)', '(road y z) (road z y)')
    if 'no_not' in features:
        rules += '''- Write only positive facts. The word not must not appear anywhere in the problem
  file: facts that are false at the start are simply not listed.
'''
    example = '' if 'example' not in features else f'''
Example. For this description:
{EXAMPLE_DESCRIPTION}
the problem file is:
{example_pddl}
'''
    return f'''{rules}{example}
Instance:
{describe(instance)}

Use (define (problem {instance["id"]}) ...). Return only the PDDL problem, with no explanations or Markdown.'''


def repair_prompt(first_prompt, previous_pddl, reason):
    return f'''{first_prompt}

Your previous answer was:
{previous_pddl}

It was rejected: {reason}
Write the corrected PDDL problem file. Return only the PDDL problem, with no explanations or Markdown.'''


def extract_pddl(text):
    """Toma el bloque (define ...) de la respuesta, aunque venga con Markdown."""
    text = re.sub(r'```[a-zA-Z]*', '', text)
    start = text.lower().find('(define')
    if start < 0:
        return None
    depth = 0
    for i in range(start, len(text)):
        if text[i] == '(':
            depth += 1
        elif text[i] == ')':
            depth -= 1
            if depth == 0:
                return text[start:i + 1] + '\n'
    return text[start:]  # sin cerrar: el parser dará el error


def generate(prompt, seed, *, model, url, timeout, temperature, num_predict,
             cache_dir, model_revision, bypass_cache=False):
    """Una llamada a Ollama con la misma caché que direct.py. Nunca lanza errores de red."""
    request = {"model": model, "prompt": prompt, "stream": False,
               "options": {"seed": seed, "temperature": temperature, "num_predict": num_predict}}
    key = cache_key({"url": url, "request": request, "model_revision": model_revision})
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_path = cache_dir / (key + ".json")
    out = {'cache_key': key, 'cached': False, 'generation_seconds': None, 'text': None,
           'done_reason': None, 'prompt_eval_count': None, 'eval_count': None, 'error': None}
    try:
        if not bypass_cache and cache_path.exists():
            entry = json.loads(cache_path.read_text(encoding='utf-8'))
            response, out['cached'] = entry['response'], True
            out['generation_seconds'] = entry.get('generation_seconds')
        else:
            began = time.monotonic()
            http_request = urllib.request.Request(url, data=json.dumps(request).encode('utf-8'),
                                                  headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(http_request, timeout=timeout) as reply:
                response = json.load(reply)
            out['generation_seconds'] = time.monotonic() - began
            if not isinstance(response, dict) or not isinstance(response.get('response'), str):
                raise ValueError('Ollama response has no response string')
            entry = {"url": url, "request": request, "response": response,
                     "model_revision": model_revision, "generation_seconds": out['generation_seconds']}
            archive = cache_dir / (key + "-" + uuid.uuid4().hex + ".json")
            archive.write_text(json.dumps(entry, indent=2, ensure_ascii=False), encoding='utf-8')
            if not bypass_cache:
                temporary = cache_dir / (key + "-" + uuid.uuid4().hex + ".tmp")
                temporary.write_text(json.dumps(entry, indent=2, ensure_ascii=False), encoding='utf-8')
                temporary.replace(cache_path)
        out.update(text=response['response'], done_reason=response.get('done_reason'),
                   prompt_eval_count=response.get('prompt_eval_count'),
                   eval_count=response.get('eval_count'))
        out['status'] = 'truncated' if response.get('done_reason') == 'length' else 'ok'
    except (TimeoutError, socket.timeout) as exc:
        out.update(status='llm_timeout', error=str(exc))
    except urllib.error.URLError as exc:
        timed_out = isinstance(exc.reason, (TimeoutError, socket.timeout))
        out.update(status='llm_timeout' if timed_out else 'llm_error', error=str(exc))
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        out.update(status='llm_error', error=str(exc))
    out['request'] = request
    return out


# Resultado de un intento -> se puede reparar (y con qué mensaje) o es definitivo.
def reason_for(outcome, attempt):
    if outcome == 'truncated':
        return 'your answer was cut off before the end. Write a shorter, complete problem file.'
    if outcome == 'no_pddl':
        return 'it does not contain a (define (problem ...)) block.'
    if outcome == 'parse_error':
        return (f'the PDDL parser reported: {attempt["solver"].get("error")}. '
                'Use only the objects you declared and the predicates of the domain, with no '
                'not, variables or "_", and check that every parenthesis is closed.')
    if outcome == 'no_plan':
        return ('the planner proved that this problem has no solution, so some fact is missing '
                'or wrong. Check every road in both directions, the load levels, the next facts, '
                'and the truck and package positions.')
    if outcome == 'invalid_plan':
        v = attempt['verifier']
        action = attempt['solver']['plan']['actions'][v['index']] if v['index'] is not None else None
        where = f'action {v["index"] + 1} {json.dumps(action)}' if action else 'the final state'
        return (f'the plan computed from your problem is not legal in the real instance: '
                f'{where} failed ({v["category"]}: {v["detail"]}). Your problem file does not '
                f'match the description.')
    return None  # llm_error, llm_timeout, solver_timeout y accepted no se reparan


def full_reason(outcome, attempt, lint_hints):
    """Mensaje de reparación; con lint_hints añade lo que detecta el revisor de invariantes."""
    reason = reason_for(outcome, attempt)
    issues = attempt.get('lint') or []
    if reason and lint_hints and issues:
        shown = issues[:12]
        more = f' (and {len(issues) - len(shown)} more)' if len(issues) > len(shown) else ''
        reason += ' A checker of the domain rules also found: ' + '; '.join(shown) + more + '.'
    return reason


def run_one(instance, seed, *, domain_file, domain_text, max_attempts, solver_time_limit,
            prompt_version, lint_hints=True, **llm):
    began = time.monotonic()
    first_prompt = make_prompt(instance, domain_text, prompt_version)
    prompt, attempts = first_prompt, []
    for number in range(1, max_attempts + 1):
        gen = generate(prompt, seed, **llm)
        attempt = {'attempt': number, 'llm': gen, 'pddl': None, 'solver': None, 'verifier': None}
        attempts.append(attempt)
        if gen['status'] in ('llm_error', 'llm_timeout'):
            attempt['outcome'] = gen['status']
        elif gen['status'] == 'truncated':
            attempt['outcome'] = 'truncated'
        else:
            pddl = extract_pddl(gen['text'])
            attempt['pddl'] = pddl
            if pddl is None:
                attempt['outcome'] = 'no_pddl'
            else:
                attempt['lint'] = lint(pddl)
                with tempfile.TemporaryDirectory() as tmp:
                    path = Path(tmp) / 'problem.pddl'
                    path.write_text(pddl, encoding='utf-8')
                    res = solve(domain_file, path, solver_time_limit)
                attempt['solver'] = res
                if res['status'] == 'error':
                    attempt['outcome'] = 'parse_error'
                elif res['status'] in ('no_plan', 'timeout'):
                    attempt['outcome'] = 'no_plan' if res['status'] == 'no_plan' else 'solver_timeout'
                else:
                    category, detail, index = evaluate_plan(instance, res['plan'])
                    attempt['verifier'] = {'category': category, 'detail': detail, 'index': index}
                    attempt['outcome'] = 'accepted' if category is None else 'invalid_plan'
        reason = full_reason(attempt['outcome'], attempt, lint_hints)
        if attempt['outcome'] == 'accepted' or reason is None:
            break
        attempt['repair_reason'] = reason
        prompt = repair_prompt(first_prompt, attempt['pddl'] or gen.get('text') or '', reason)
    last = attempts[-1]
    accepted = last['outcome'] == 'accepted'
    llm_seconds = sum(a['llm']['generation_seconds'] or 0 for a in attempts)
    solver_seconds = sum((a['solver'] or {}).get('elapsed_seconds') or 0 for a in attempts)
    return {
        'instance_id': instance['id'], 'arm': 'hybrid', 'seed': seed, 'level': instance.get('level'),
        'prompt_version': prompt_version, 'max_attempts': max_attempts, 'lint_hints': lint_hints,
        'status': 'ok' if accepted else last['outcome'],
        'error': None if accepted else (last.get('repair_reason') or last['llm'].get('error')
                                        or (last['solver'] or {}).get('error')),
        'plan': last['solver']['plan'] if accepted else None,
        'plan_length': last['solver']['plan_length'] if accepted else None,
        'n_attempts': len(attempts), 'attempts': attempts,
        'cached': any(a['llm']['cached'] for a in attempts),
        'llm_seconds': llm_seconds, 'solver_seconds': solver_seconds,
        # Tiempo de extremo a extremo con la generación original del LLM (aunque venga de caché).
        'generation_seconds': llm_seconds + solver_seconds,
        'elapsed_seconds': time.monotonic() - began,
        'prompt_tokens': sum(a['llm']['prompt_eval_count'] or 0 for a in attempts),
        'output_tokens': sum(a['llm']['eval_count'] or 0 for a in attempts),
        'expanded': sum((a['solver'] or {}).get('expanded') or 0 for a in attempts),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('instances', type=Path)
    parser.add_argument('--output', type=Path, required=True, help='JSONL nuevo; no se sobrescribe salvo con --resume')
    parser.add_argument('--resume', action='store_true', help='añade los pares instancia/semilla que falten')
    parser.add_argument('--seeds', type=int, nargs='+', default=[1, 2, 3])
    parser.add_argument('--levels', type=int, nargs='+', help='solo estos niveles')
    parser.add_argument('--limit', type=int, help='solo las primeras N instancias (pruebas)')
    parser.add_argument('--ids', nargs='+', help='solo estas instancias (pruebas)')
    parser.add_argument('--domain', type=Path, default=DEFAULT_DOMAIN)
    parser.add_argument('--prompt-version', default=PROMPT_VERSION, choices=sorted(FEATURES))
    parser.add_argument('--max-attempts', type=int, default=2, help='intentos de traducción en total')
    parser.add_argument('--no-lint-hints', action='store_true', help='no añadir los hallazgos del revisor al mensaje de reparación')
    parser.add_argument('--solver-time-limit', type=float, default=120.0, help='segundos por llamada al BFS')
    parser.add_argument('--model', default='qwen2.5:3b')
    parser.add_argument('--model-revision', default='unverified')
    parser.add_argument('--url', default='http://127.0.0.1:11434/api/generate')
    parser.add_argument('--timeout', type=float, default=120.0, help='tiempo límite HTTP en segundos')
    parser.add_argument('--temperature', type=float, default=0.2)
    parser.add_argument('--num-predict', type=int, default=1500)
    parser.add_argument('--cache-dir', type=Path, default=ROOT / '.llm_cache')
    parser.add_argument('--bypass-cache', action='store_true')
    args = parser.parse_args(argv)

    instances = json.loads(args.instances.read_text(encoding='utf-8'))
    if isinstance(instances, dict):
        instances = [instances]
    if args.levels:
        instances = [i for i in instances if i.get('level') in args.levels]
    if args.ids:
        instances = [i for i in instances if i['id'] in args.ids]
    if args.limit:
        instances = instances[:args.limit]
    done = set()
    if args.resume and args.output.exists():
        for line in args.output.read_text(encoding='utf-8').splitlines():
            row = json.loads(line)
            done.add((row['instance_id'], row['seed']))
    domain_text = args.domain.read_text(encoding='utf-8')
    machine = {'platform': platform.platform(), 'processor': platform.processor(),
               'python': platform.python_version()}
    llm = dict(model=args.model, url=args.url, timeout=args.timeout, temperature=args.temperature,
               num_predict=args.num_predict, cache_dir=args.cache_dir,
               model_revision=args.model_revision, bypass_cache=args.bypass_cache)
    counts = {}
    with args.output.open('a' if args.resume else 'x', encoding='utf-8', newline='\n') as output:
        for seed in args.seeds:
            for inst in instances:
                if (inst['id'], seed) in done:
                    continue
                row = run_one(inst, seed, domain_file=args.domain, domain_text=domain_text,
                              max_attempts=args.max_attempts, solver_time_limit=args.solver_time_limit,
                              prompt_version=args.prompt_version,
                              lint_hints=not args.no_lint_hints, **llm)
                row.update(model=args.model, model_revision=args.model_revision,
                           temperature=args.temperature, num_predict=args.num_predict,
                           solver_time_limit=args.solver_time_limit, machine=machine)
                output.write(json.dumps(row, ensure_ascii=False) + '\n')
                output.flush()
                counts[row['status']] = counts.get(row['status'], 0) + 1
                trail = ' -> '.join(a['outcome'] for a in row['attempts'])
                print(f"{inst['id']} semilla {seed}: {row['status']} [{trail}] "
                      f"{row['generation_seconds']:.1f} s", flush=True)
    print('resumen:', counts)


if __name__ == '__main__':
    main()
