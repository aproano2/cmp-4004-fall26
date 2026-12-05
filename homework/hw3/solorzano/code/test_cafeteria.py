"""Pruebas de la parte 3. Ejecutar desde h3/code:  python test_cafeteria.py"""
import itertools

from cafeteria import (CATEGORIAS, NIVELES, generar_pedido, parsear_respuesta,
                       puntaje, resolver, verificar, _opciones)
from swarm import SEED


def fuerza_bruta(pedido):
    """Prueba todos los combos posibles; sirve para validar el branch and bound."""
    ops = _opciones(pedido)
    listas = [ops["plato"], ops["bebida"], ops["acompañante"] + [None], ops["postre"] + [None]]
    mejor = -1
    for combo in itertools.product(*listas):
        ids = [p.id for p in combo if p is not None]
        if not verificar(pedido, ids):
            mejor = max(mejor, puntaje(pedido, ids))
    return mejor


def test_optimo_igual_a_fuerza_bruta():
    for nivel in NIVELES:
        for s in range(SEED, SEED + 10):
            p = generar_pedido(nivel, s)
            bf = fuerza_bruta(p)
            for orden in ("catalogo", "puntaje"):
                r = resolver(p, orden)
                assert r.puntaje == bf, (p.nombre, orden, r.puntaje, bf)
                assert not verificar(p, r.combo)


def test_hibrido_optimo_con_cualquier_sugerencia():
    p = generar_pedido("mediano", SEED)
    opt = resolver(p, "catalogo").puntaje
    ids = [x.id for x in p.catalogo]
    for sug in ([], ids[:3], ["P99", "P01"], resolver(p, "catalogo").combo):
        r = resolver(p, "sugerencia", sugerencia=sug)
        assert r.puntaje == opt and not verificar(p, r.combo)


def test_verificador_detecta_errores():
    p = generar_pedido("pequeño", SEED)
    assert verificar(p, []) == ["formato"]
    assert "id_inexistente" in verificar(p, ["P99"])
    platos = [x.id for x in p.catalogo if x.categoria == "plato"]
    assert "estructura" in verificar(p, platos[:2])


def test_parser():
    assert parsear_respuesta('ok {"combo": ["P01","p02"]} fin') == (["P01", "P02"], "json")
    assert parsear_respuesta("elijo P03 y P07") == (["P03", "P07"], "regex")
    assert parsear_respuesta("no sé")[1] == "ilegible"


if __name__ == "__main__":
    for nombre, f in list(globals().items()):
        if nombre.startswith("test_"):
            f()
            print("ok", nombre)
