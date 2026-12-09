"""Consulta al LLM, extracción de la ruta y clasificación de fallos"""

import csv
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))  #para importar aicourse desde code/

from aicourse import LLM 
from prompts_llm import VERSIONES 
from verificador import validar_ruta  


MODELO = "qwen2.5:3b"
CACHE = str(RAIZ / ".llm_cache")
TIMEOUT_S = 300

#una lista JSON de pares de enteros: [[f,c],[f,c],...]
PATRON_RUTA = re.compile(r"\[\s*\[\s*-?\d+\s*,\s*-?\d+\s*\](?:\s*,\s*\[\s*-?\d+\s*,\s*-?\d+\s*\])*\s*\]")

#orden fijo para tablas y figuras
CATEGORIAS = [
    "óptima",
    "válida pero más larga",
    "formato inválido",
    "fuera de rango",
    "choca con muro",
    "salto o diagonal",
    "inicio incorrecto",
    "no llega a la meta",
    "error del backend",
]

#motivo del verificador -> categoría de la taxonomía
DESDE_VERIFICADOR = {
    "formato de ruta inválido": "formato inválido",
    "ruta vacía": "formato inválido",
    "coordenada inválida": "formato inválido",
    "fuera de rango": "fuera de rango",
    "choca con muro": "choca con muro",
    "movimiento inválido": "salto o diagonal",
    "inicio incorrecto": "inicio incorrecto",
    "no llega a la meta": "no llega a la meta",
}

#fallos que el verificador detecta solo; el único silencioso es "válida pero más larga" que necesita BFS para descubrirse
DETECTABLE_SIN_BFS = {c: c != "válida pero más larga" for c in CATEGORIAS}

def crear_llm(backend="ollama", temperatura=0.5):
    return LLM(backend=backend, model=MODELO, cache_dir=CACHE,
               temperature=temperatura, timeout=TIMEOUT_S)

def extraer_ruta(texto):
    """Devuelve la última lista de pares del texto, o None. Se toma la última porque con razonamiento paso a paso (v4) 
    el modelo puede escribir listas parciales antes de la respuesta final """
    encontradas = PATRON_RUTA.findall(texto or "")
    if not encontradas:
        return None
    try:
        return json.loads(encontradas[-1])
    except json.JSONDecodeError:
        return None

def clasificar(mapa, ruta, error=None):
    """Devuelve (valida, optima, costo, categoria, motivo_verificador)."""
    if error:
        return False, False, None, "error del backend", error
    if ruta is None:
        return False, False, None, "formato inválido", "no se encontró una lista de coordenadas"

    valida, costo, motivo = validar_ruta(mapa, ruta)
    if not valida:
        return False, False, None, DESDE_VERIFICADOR.get(motivo, "formato inválido"), motivo
    if costo == mapa["optimal_cost"]:
        return True, True, costo, "óptima", motivo
    return True, False, costo, "válida pero más larga", "costo distinto al de BFS"

def consultar(llm, mapa, version, semilla):
    """Una consulta al LLM para un mapa. Devuelve una fila lista para el CSV."""
    prompt = VERSIONES[version](mapa)
    r = llm.complete(prompt, seed=semilla)

    #total_duration viene de Ollama y se guarda en la caché
    if "total_duration" in r.meta:
        llm_ms = r.meta["total_duration"] / 1e6
    else:
        llm_ms = r.elapsed * 1000

    #la extracción y la verificación van fuera del tiempo medido
    ruta = extraer_ruta(r.text)
    valida, optima, costo, categoria, motivo = clasificar(mapa, ruta, r.error)

    return {
        "id": mapa["id"],
        "size": mapa["size"],
        "seed": mapa["seed"],
        "method": "llm",
        "valid": valida,
        "optimal": optima,
        "cost": costo,
        "optimal_cost": mapa["optimal_cost"],
        "expanded": "",
        "time_ms": f"{llm_ms:.3f}",
        "reason": motivo,
        "llm_seed": semilla,
        "temperature": llm.temperature,
        "model": llm.model,
        "backend": llm.backend,
        "prompt_version": version,
        "category": categoria,
        "detectable_without_bfs": DETECTABLE_SIN_BFS[categoria],
        "cached": r.cached,
        "wall_ms": f"{r.elapsed * 1000:.3f}",
        "tokens_out": r.meta.get("eval_count", ""),
        "route": json.dumps(ruta, separators=(",", ":")) if ruta is not None else "",
    }

COLUMNAS = [
    "id", "size", "seed", "method", "valid", "optimal", "cost", "optimal_cost",
    "expanded", "time_ms", "reason", "llm_seed", "temperature", "model",
    "backend", "prompt_version", "category", "detectable_without_bfs",
    "cached", "wall_ms", "tokens_out", "route",
]

def cargar_rutas_llm(archivo=RAIZ / "results" / "llm.csv"):
    """Para el híbrido: {(id, llm_seed): {"ruta", "valid", "time_ms"}}."""
    rutas = {}
    with open(archivo, encoding="utf-8", newline="") as f:
        for fila in csv.DictReader(f):
            rutas[(fila["id"], int(fila["llm_seed"]))] = {
                "ruta": json.loads(fila["route"]) if fila["route"] else None,
                "valid": fila["valid"] == "True",
                "time_ms": float(fila["time_ms"]),
            }
    return rutas

if __name__ == "__main__":
    #pruebas rápidas del extractor y del clasificador, sin modelo
    ejemplo = json.loads((RAIZ / "data" / "mapa_ejemplo.json").read_text(encoding="utf-8"))
    ejemplo["optimal_cost"] = 8
    casos = {
        "óptima": "[[0,0],[0,1],[0,2],[1,2],[2,2],[2,3],[2,4],[3,4],[4,4]]",
        "con texto alrededor": "Claro, la ruta es:\n[[0,0],[0,1],[0,2],[1,2],[2,2],[2,3],[2,4],[3,4],[4,4]]\n¡Listo!",
        "más larga": "[[0,0],[0,1],[0,2],[1,2],[2,2],[2,1],[2,2],[2,3],[2,4],[3,4],[4,4]]",
        "muro": "[[0,0],[1,0],[2,0]]",
        "diagonal": "[[0,0],[1,1]]",
        "sin lista": "No puedo resolver esto.",
        "tuplas": "(0,0), (0,1), (0,2)",
        "v4 con RUTA final": "Primero [[0,0],[0,1]] ...\nRUTA: [[0,0],[0,1],[0,2],[1,2],[2,2],[2,3],[2,4],[3,4],[4,4]]",
    }
    for nombre, texto in casos.items():
        print(f"{nombre:<20}", clasificar(ejemplo, extraer_ruta(texto))[3])
