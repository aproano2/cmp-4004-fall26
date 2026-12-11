"""Revisa que todo método registrado en el runner cumpla el contrato común."""
import numpy as np
import pytest

from budget import Budget
from problemas import todos_los_problemas, es_permutacion, obtener, instancia_tsp
from correr_todo import ALGORITMOS, APLICA, puntos_traza

PROBLEMAS = todos_los_problemas()
CASOS = [(alg, i) for i, p in enumerate(PROBLEMAS) for alg in APLICA[p.tipo]]


def test_presupuestos_y_tamanos():
    assert [(p.nombre, p.tamano, p.presupuesto) for p in PROBLEMAS] == [
        ("rastrigin", 2, 20_000), ("rastrigin", 10, 100_000), ("rastrigin", 30, 300_000),
        ("rosenbrock", 2, 20_000), ("rosenbrock", 10, 100_000), ("rosenbrock", 30, 300_000),
        ("tsp", 20, 20_000), ("tsp", 30, 30_000), ("tsp", 50, 50_000)]


def test_optimos_conocidos():
    assert obtener("rastrigin", 10).f(np.zeros(10)) == 0
    assert obtener("rosenbrock", 30).f(np.ones(30)) == 0


def test_tsp_igual_al_soporte_del_estudio():
    from _soporte_local import todos_los_problemas as provisional
    for a, b in zip(PROBLEMAS[6:], provisional()[6:]):
        np.testing.assert_array_equal(a.dist, b.dist)


@pytest.mark.parametrize("alg,indice", CASOS)
def test_gasta_presupuesto_exacto_y_devuelve_lo_mejor(alg, indice):
    p = PROBLEMAS[indice]
    b = Budget(p.f, 300)
    x = ALGORITMOS[alg](b, p, np.random.default_rng(3))
    assert b.used == 300
    if p.tipo == "tsp":
        assert es_permutacion(x, p.tamano)
    assert p.f(x) == pytest.approx(b.best)


@pytest.mark.parametrize("alg,indice", CASOS)
def test_misma_semilla_mismo_resultado(alg, indice):
    p = PROBLEMAS[indice]
    vals = []
    for _ in range(2):
        b = Budget(p.f, 200)
        ALGORITMOS[alg](b, p, np.random.default_rng(7))
        vals.append(b.trace)
    assert vals[0] == vals[1]


def test_puntos_traza():
    pts = puntos_traza(20_000)
    assert len(pts) == 100 and pts[0] == 200 and pts[-1] == 20_000
