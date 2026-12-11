"""Parte 3: corre los tres brazos sobre los 30 pedidos y guarda los resultados.

Ejecutar desde h3/code (con Ollama abierto y qwen2.5:3b descargado):

    python run_cafeteria.py                 # usa Ollama
    python run_cafeteria.py --backend echo  # solo para probar la tubería, NO reportar

Las respuestas del modelo quedan en h3/.llm_cache, así que volver a correr el
script no repite la inferencia.
"""
import argparse
import csv
import json
import os
import sys
from pathlib import Path

H3 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(H3))  # para importar aicourse

from aicourse.llm import LLM  # noqa: E402
from cafeteria import (generar_pedidos, parsear_respuesta, precio_combo,  # noqa: E402
                       prompt_llm, puntaje, resolver, verificar)
from swarm import SEED  # noqa: E402

SEEDS = range(SEED, SEED + 10)
RESULTS = H3 / "results"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", default="ollama")
    ap.add_argument("--model", default="qwen2.5:3b")
    ap.add_argument("--prompt", default="v1", choices=["v1", "v2"],
                    help="v2 quita el ejemplo de 2 ids del formato de respuesta")
    args = ap.parse_args()

    os.environ.setdefault("AICOURSE_NUM_CTX", "8192")
    llm = LLM(backend=args.backend, model=args.model, cache_dir=str(H3 / ".llm_cache"),
              temperature=0.0, seed=0, timeout=900)
    pedidos = generar_pedidos(SEEDS)
    RESULTS.mkdir(exist_ok=True)

    filas = []
    crudas = []
    for k, ped in enumerate(pedidos, 1):
        opt = resolver(ped, "catalogo")
        afinado = resolver(ped, "puntaje")

        r = llm.complete(prompt_llm(ped, args.prompt))
        ids, lectura = parsear_respuesta(r.text) if not r.error else ([], "error")
        errores = verificar(ped, ids)
        valido = not errores
        score_llm = puntaje(ped, ids) if valido else 0

        hib = resolver(ped, "sugerencia", sugerencia=ids, usar_cota=True)
        hib_sin_cota = resolver(ped, "sugerencia", sugerencia=ids, usar_cota=False)
        assert hib.puntaje == opt.puntaje == hib_sin_cota.puntaje, ped.nombre

        por_id = ped.por_id()
        filas.append({
            "pedido": ped.nombre, "nivel": ped.nivel, "seed": ped.seed,
            "productos": len(ped.catalogo), "presupuesto": ped.presupuesto,
            "vegetariano": int(ped.vegetariano), "sin_lacteos": int(ped.sin_lacteos),
            "optimo": opt.puntaje, "combo_optimo": " ".join(opt.combo),
            "nodos_clasico": opt.nodos, "seg_clasico": f"{opt.segundos:.6f}",
            "nodos_clasico_puntaje": afinado.nodos,
            "llm_lectura": lectura, "llm_combo": " ".join(ids),
            "llm_valido": int(valido), "llm_errores": ";".join(errores),
            "llm_puntaje": score_llm,
            "llm_optimo": int(valido and score_llm == opt.puntaje),
            "llm_precio_real": precio_combo([por_id[i] for i in dict.fromkeys(ids) if i in por_id]),
            "llm_seg": f"{r.meta.get('total_duration', 0) / 1e9:.3f}" if r.meta else "",
            "llm_tokens_entrada": r.meta.get("prompt_eval_count", ""),
            "llm_tokens_salida": r.meta.get("eval_count", ""),
            "llm_cache": int(r.cached),
            "nodos_hibrido": hib.nodos, "seg_hibrido": f"{hib.segundos:.6f}",
            "nodos_hibrido_sin_cota": hib_sin_cota.nodos,
        })
        crudas.append({"pedido": ped.nombre, "respuesta": r.text, "error": r.error})
        estado = "válido" if valido else ",".join(errores)
        print(f"[{k:>2}/{len(pedidos)}] {ped.nombre:18} óptimo {opt.puntaje:>2} | LLM {score_llm:>2} ({estado}) | "
              f"nodos {opt.nodos} -> {hib.nodos}", flush=True)

    sufijo = "" if args.prompt == "v1" else f"_{args.prompt}"
    with (RESULTS / f"cafeteria_runs{sufijo}.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)
    with (RESULTS / f"cafeteria_llm_raw{sufijo}.jsonl").open("w", encoding="utf-8") as f:
        for c in crudas:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    print(f"{len(filas)} pedidos guardados en {RESULTS} ({llm.calls_made} llamadas reales al modelo)")


if __name__ == "__main__":
    main()
