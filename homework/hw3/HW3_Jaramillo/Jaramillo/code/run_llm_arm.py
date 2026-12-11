"""Parte 3 — brazo LLM, opción A (FunSearch) contra GA sobre parámetros.

Uso (desde la carpeta barrera/, con Ollama abierto y `ollama pull qwen2.5:3b` hecho):
    python code/run_llm_arm.py ga                 # GA-params, 10 semillas, B=50 y B=500
    python code/run_llm_arm.py llm                # FunSearch: 5 corridas × 50 muestras
    python code/run_llm_arm.py test               # puntúa los mejores en el set de prueba
    python code/run_llm_arm.py all                # las tres cosas

Opciones: --runs 5 --samples 50 --model qwen2.5:3b --backend ollama|manual|fake
          --temperature 0.8

Presupuesto igual (definición que se defiende en el REPORT, §6):
    1 unidad = 1 llamada al evaluador = puntuar UNA heurística candidata en las
    8 instancias de entrenamiento. FunSearch y GA-params reciben B = 50 unidades
    por corrida. Cada muestra del LLM gasta su unidad AUNQUE no compile, se cuelgue
    o repita un programa: la falla es parte del costo del generador. Tokens y
    segundos se reportan aparte, nunca se convierten en evaluaciones.

Todo lo que devuelve el LLM queda en .llm_cache/ (si se corta, el mismo comando
sigue donde quedó y las corridas repetidas no tocan el modelo).
"""
import argparse
import csv
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import funsearch as F                      # noqa: E402
from llm import LLM                        # noqa: E402
from tsp_algs import two_opt_delta_local   # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
try:                                  # consola de Windows: acentos y flechas
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass
RES = ROOT / "results"
GA_SEEDS = list(range(300, 310))
GA_BUDGETS = (50, 500)


def _write(path, rows):
    path.parent.mkdir(exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"  → {path.relative_to(ROOT)} ({len(rows)} filas)", flush=True)


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def cmd_ga():
    hist_rows, best_rows = [], []
    for B in GA_BUDGETS:
        for s in GA_SEEDS:
            t0 = time.perf_counter()
            w, score, hist = F.ga_params(B, np.random.default_rng(s))
            wall = time.perf_counter() - t0
            best = np.inf
            for used, sc, el in hist:
                best = min(best, sc)
                hist_rows.append({"budget": B, "seed": s, "eval": used, "score": sc,
                                  "best_so_far": best, "elapsed_s": round(el, 3)})
            best_rows.append({"budget": B, "seed": s, "train_score": score,
                              "w0_startXprogress": w[0], "w1_start": w[1],
                              "w2_mean_rest": w[2], "w3_min_rest": w[3],
                              "wall_s": round(wall, 2)})
            print(f"  GA-params B={B} semilla {s}: {score:.4f} ({wall:.1f} s)", flush=True)
    _write(RES / "llm_ga_params_history.csv", hist_rows)
    _write(RES / "llm_ga_params_best.csv", best_rows)


def cmd_llm(args):
    llm = LLM(backend=args.backend, model=args.model)
    all_rec = []
    best_md = ["# Mejor heurística de cada corrida FunSearch\n",
               f"Modelo: `{args.model}` · temperatura {args.temperature} · "
               f"{args.samples} llamadas al evaluador por corrida\n"]
    t0 = time.perf_counter()
    for r in range(args.runs):
        print(f"FunSearch corrida {r} ...", flush=True)
        rec, db = F.funsearch_run(llm, r, args.samples, temperature=args.temperature)
        all_rec += rec
        score, code = db[0]
        (RES / "llm_programs").mkdir(parents=True, exist_ok=True)
        (RES / "llm_programs" / f"run{r}_best.py").write_text(
            f"# corrida {r} · puntaje de entrenamiento {score:.4f}\n{code}", encoding="utf-8")
        for rank, (sc, cd) in enumerate(db[:3]):
            (RES / "llm_programs" / f"run{r}_top{rank + 1}.py").write_text(
                f"# corrida {r} · top {rank + 1} · puntaje {sc:.4f}\n{cd}", encoding="utf-8")
        best_md.append(f"\n## Corrida {r} — puntaje {score:.4f}\n\n```python\n{code.strip()}\n```\n")
        _write(RES / "llm_samples.csv", all_rec)          # se guarda tras cada corrida
    (RES / "llm_best_programs.md").write_text("\n".join(best_md), encoding="utf-8")
    llm.prune() if args.backend != "fake" else None
    print(f"FunSearch listo en {time.perf_counter() - t0:.0f} s")


def cmd_test():
    """Puntúa en 30 instancias NUNCA vistas (10 de 20, 30 y 50 ciudades)."""
    arms = []                                         # (brazo, id, priority)
    arms.append(("NN", 0, F.nn_priority))
    for row in _read(RES / "llm_ga_params_best.csv"):
        w = [float(row[k]) for k in ("w0_startXprogress", "w1_start", "w2_mean_rest",
                                       "w3_min_rest")]
        arms.append((f"GA-params B={row['budget']}", int(row["seed"]),
                     F.make_param_priority(w)))
    prog_dir = RES / "llm_programs"
    llm_files = sorted(prog_dir.glob("run*_best.py")) if prog_dir.exists() else []
    for f in llm_files:
        run = int(f.stem.split("_")[0][3:])
        code = "\n".join(l for l in f.read_text(encoding="utf-8").splitlines()
                         if not l.startswith("# corrida"))
        ev = F.evaluate_code(code, spec=F.TEST_SPEC, timeout=120)
        arms.append(("FunSearch", run, ("precomputed", ev)))
    rows = []
    for name, ident, pr in arms:
        if isinstance(pr, tuple):                     # LLM: evaluado en el sandbox
            ev = pr[1]
            ratios = ev["ratios"] or [None] * len(F.TEST_SPEC)
            status = ev["status"]
        else:
            _, ratios = F.score_priority(pr, F.TEST_SPEC)
            status = "ok"
        for (n, seed), ratio in zip(F.TEST_SPEC, ratios):
            rows.append({"arm": name, "id": ident, "n": n, "instance_seed": seed,
                         "ratio_vs_nn": ratio, "status": status})
    # referencia: NN + 2-opt hasta óptimo local (no participa del presupuesto)
    for n, seed in F.TEST_SPEC:
        D = F.make_instance(n, seed)
        t = two_opt_delta_local(D, np.array(F.build_tour(D, F.nn_priority)))
        rows.append({"arm": "NN+2opt (ref.)", "id": 0, "n": n, "instance_seed": seed,
                     "ratio_vs_nn": F.tour_length(D, t) / F.nn_length(n, seed), "status": "ok"})
    _write(RES / "llm_test.csv", rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["ga", "llm", "test", "all"])
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--samples", type=int, default=50)
    ap.add_argument("--model", default="qwen2.5:3b")
    ap.add_argument("--backend", default="ollama")
    ap.add_argument("--temperature", type=float, default=0.8)
    a = ap.parse_args()
    if a.what in ("ga", "all"):
        cmd_ga()
    if a.what in ("llm", "all"):
        cmd_llm(a)
    if a.what in ("test", "all"):
        cmd_test()
