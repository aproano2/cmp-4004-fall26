"""Pruebas del híbrido. Ejecutar desde la raíz:  python code/test_hibrido.py"""
import json
from pathlib import Path

from astar import astar
from hibrido import hibrido
from verificador import validar_ruta

MAPAS = json.loads((Path(__file__).resolve().parents[1] / "data" / "mapas.json").read_text(encoding="utf-8"))


def es_optima(mapa, ruta):
    valida, costo, _ = validar_ruta(mapa, ruta)
    return valida and costo == mapa["optimal_cost"]


def test_ablacion_es_el_mismo_astar():
    # sin cota, el híbrido debe expandir exactamente lo mismo que A* de la parte 1
    for mapa in MAPAS:
        _, nodos = astar(mapa)
        r = hibrido(mapa, None, usar_cota=False)
        assert r["expandidos"] == nodos and es_optima(mapa, r["ruta"]), mapa["id"]


def test_ruta_optima_del_llm_ahorra_nodos():
    for mapa in MAPAS:
        ruta, nodos = astar(mapa)
        r = hibrido(mapa, [list(c) for c in ruta])
        assert es_optima(mapa, r["ruta"]) and r["expandidos"] <= nodos, mapa["id"]
        assert r["origen"] == "llm_confirmada"


def test_ruta_valida_pero_larga_se_mejora():
    for mapa in MAPAS:
        ruta, _ = astar(mapa)
        larga = [list(c) for c in ruta[:2]] + [list(ruta[0])] + [list(c) for c in ruta[1:]]  # ida y vuelta
        assert validar_ruta(mapa, larga)[1] == mapa["optimal_cost"] + 2
        r = hibrido(mapa, larga)
        assert es_optima(mapa, r["ruta"]) and r["origen"] == "astar_mejoro_llm", mapa["id"]


def test_ruta_invalida_usa_respaldo_clasico():
    for mapa in MAPAS:
        for mala in (None, [[0, 0], [1, 1]], [[0, 0]], "no es ruta"):
            r = hibrido(mapa, mala)
            assert r["respaldo_clasico"] and not r["uso_cota"] and es_optima(mapa, r["ruta"])


if __name__ == "__main__":
    for nombre, f in list(globals().items()):
        if nombre.startswith("test_"):
            f()
            print("ok", nombre)
