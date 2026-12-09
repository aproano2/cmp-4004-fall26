"""Parte 3: enfoque híbrido (LLM + verificador + A*) y ablación.

Cómo funciona el híbrido en cada mapa:
  1. Toma la ruta que propuso el LLM en cada corrida de results/llm.csv
     (parte 2: 120 mapas x 3 semillas del modelo = 360 corridas).
  2. El verificador la revisa. Si es válida, su costo U es una cota superior
     segura: ya sabemos que existe una ruta de costo U.
  3. A* con Manhattan busca, pero descarta todo nodo con g + h >= U, porque
     con una heurística admisible ese nodo no puede llevar a una ruta MÁS CORTA
     que U. Si A* encuentra una más corta, la devuelve; si no, la ruta del LLM
     ya era óptima y se devuelve esa.
  4. Si la ruta del LLM no es válida (o no hay respuesta), se corre A* normal:
     es el "respaldo clásico".
Así el híbrido siempre devuelve una ruta óptima; la sugerencia del LLM solo
puede cambiar cuánto trabajo hace A*.

Ablación: el mismo código, los mismos mapas y la misma sugerencia, pero sin la
cota (usar_cota=False). Mide cuánto aporta la cota y nada más.

Tiempo total del híbrido = tiempo de la consulta al LLM + verificación + A*.

Ejecutar desde la raíz del proyecto:
    python code/hibrido.py                       # usa results/llm.csv de la parte 2
"""
import csv
import json
import sys
from heapq import heappop, heappush
from pathlib import Path
from time import perf_counter

from astar import manhattan
from bfs import vecinos
from verificador import validar_ruta

RAIZ = Path(__file__).resolve().parents[1]
RESULTS = RAIZ / "results"


def astar_con_cota(mapa, cota=None):
    """A* igual al de astar.py, pero si recibe `cota` (costo de una ruta válida
    ya conocida) no guarda nodos con f = g + h >= cota.
    Devuelve (ruta o None, nodos expandidos, nodos podados por la cota)."""
    grid = mapa["grid"]
    inicio = tuple(mapa["start"])
    meta = tuple(mapa["goal"])
    limite = float("inf") if cota is None else cota
    podados = 0
    if manhattan(inicio, meta) >= limite:
        return None, 0, 1
    pendientes = [(manhattan(inicio, meta), 0, inicio)]
    costos = {inicio: 0}
    padres = {inicio: None}
    expandidos = 0

    while pendientes:
        _, costo, actual = heappop(pendientes)
        if costo != costos[actual]:
            continue
        if actual == meta:
            ruta = []
            while actual is not None:
                ruta.append(actual)
                actual = padres[actual]
            return ruta[::-1], expandidos, podados

        expandidos += 1
        nuevo_costo = costo + 1
        for vecina in vecinos(grid, actual):
            if nuevo_costo >= costos.get(vecina, float("inf")):
                continue
            prioridad = nuevo_costo + manhattan(vecina, meta)
            if prioridad >= limite:
                # no puede mejorar la ruta que ya tenemos
                podados += 1
                continue
            costos[vecina] = nuevo_costo
            padres[vecina] = actual
            heappush(pendientes, (prioridad, nuevo_costo, vecina))

    return None, expandidos, podados


def hibrido(mapa, ruta_llm, usar_cota=True):
    """Devuelve un dict con la ruta final y todo lo que hay que registrar."""
    if ruta_llm is None:
        llm_valida, llm_costo, llm_motivo = False, None, "formato inválido"
    else:
        llm_valida, llm_costo, llm_motivo = validar_ruta(mapa, ruta_llm)

    cota = llm_costo if (llm_valida and usar_cota) else None
    ruta, expandidos, podados = astar_con_cota(mapa, cota)

    if ruta is not None:
        origen = "astar" if not llm_valida else "astar_mejoro_llm"
    elif llm_valida:
        # A* probó que nada es más corto que la ruta del LLM
        ruta, origen = [tuple(c) for c in ruta_llm], "llm_confirmada"
    else:
        origen = "sin_ruta"

    return {
        "ruta": ruta, "expandidos": expandidos, "podados": podados,
        "llm_valida": llm_valida, "llm_costo": llm_costo, "llm_motivo": llm_motivo,
        "uso_cota": cota is not None, "respaldo_clasico": not llm_valida, "origen": origen,
    }


def leer_llm(ruta_csv):
    """Lee el CSV del LLM (parte 2). Cada fila es una corrida: un mapa con una
    semilla del modelo. Usa las columnas `id`, `llm_seed`, `route` (la ruta en
    JSON, vacía si no hubo respuesta) y `time_ms` (tiempo de la consulta)."""
    corridas = []
    with open(ruta_csv, encoding="utf-8", newline="") as f:
        for fila in csv.DictReader(f):
            texto = fila.get("route") or ""
            try:
                ruta = json.loads(texto) if texto.strip() else None
            except json.JSONDecodeError:
                ruta = None
            corridas.append({"id": fila["id"], "llm_seed": fila.get("llm_seed", ""),
                             "ruta": ruta, "llm_ms": float(fila.get("time_ms") or 0),
                             "llm_category": fila.get("category") or fila.get("reason", "")})
    return corridas


def correr(mapas, corridas, usar_cota, salida):
    por_id = {m["id"]: m for m in mapas}
    columnas = ["id", "size", "seed", "llm_seed", "method", "valid", "optimal", "cost", "optimal_cost",
                "expanded", "pruned", "time_ms", "astar_time_ms", "llm_time_ms", "reason",
                "llm_valid", "llm_cost", "llm_reason", "llm_category", "used_bound", "fallback", "source"]
    filas = []
    for c in corridas:
        mapa = por_id[c["id"]]
        t0 = perf_counter()
        r = hibrido(mapa, c["ruta"], usar_cota)
        astar_ms = (perf_counter() - t0) * 1000
        # la verificación final se hace fuera del cronómetro, como en el clásico
        if r["ruta"] is None:
            valida, costo, motivo = False, None, "sin ruta"
        else:
            valida, costo, motivo = validar_ruta(mapa, r["ruta"])
        optima = valida and costo == mapa["optimal_cost"]
        if valida and not optima:
            motivo = "costo distinto al de BFS"
        filas.append({
            "id": mapa["id"], "size": mapa["size"], "seed": mapa["seed"], "llm_seed": c["llm_seed"],
            "method": "hibrido" if usar_cota else "ablacion_sin_cota",
            "valid": valida, "optimal": optima, "cost": costo, "optimal_cost": mapa["optimal_cost"],
            "expanded": r["expandidos"], "pruned": r["podados"],
            "time_ms": f"{c['llm_ms'] + astar_ms:.3f}", "astar_time_ms": f"{astar_ms:.6f}",
            "llm_time_ms": f"{c['llm_ms']:.1f}", "reason": motivo,
            "llm_valid": r["llm_valida"], "llm_cost": r["llm_costo"], "llm_reason": r["llm_motivo"],
            "llm_category": c["llm_category"],
            "used_bound": r["uso_cota"], "fallback": r["respaldo_clasico"], "source": r["origen"],
        })
    with open(salida, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columnas)
        w.writeheader()
        w.writerows(filas)
    return filas


def main():
    llm_csv = Path(sys.argv[1]) if len(sys.argv) > 1 else RESULTS / "llm.csv"
    print(f"Propuestas del LLM: {llm_csv}")
    mapas = json.loads((RAIZ / "data" / "mapas.json").read_text(encoding="utf-8"))
    corridas = leer_llm(llm_csv)
    ids = {m["id"] for m in mapas}
    faltan = ids - {c["id"] for c in corridas}
    if faltan:
        print(f"Aviso: {len(faltan)} mapas sin propuesta del LLM")

    hib = correr(mapas, corridas, True, RESULTS / "hybrid.csv")
    abl = correr(mapas, corridas, False, RESULTS / "ablation.csv")
    for nombre, filas in (("Híbrido", hib), ("Ablación sin cota", abl)):
        n = len(filas)
        print(f"{nombre}: válidas {sum(f['valid'] for f in filas)}/{n}, "
              f"óptimas {sum(f['optimal'] for f in filas)}/{n}, "
              f"respaldo clásico {sum(f['fallback'] for f in filas)}/{n}, "
              f"nodos expandidos {sum(f['expanded'] for f in filas)}")
    print("CSV guardados en results/hybrid.csv y results/ablation.csv")


if __name__ == "__main__":
    main()
