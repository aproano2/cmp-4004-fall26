import numpy as np
import pytest
from _soporte_local import todos_los_problemas
from estudio_hiper import Budget
from alg_pso import pso
from alg_abc import abc_optimize
from alg_aco import aco


@pytest.mark.parametrize('alg,indice',[(pso,0),(pso,3),(abc_optimize,0),(abc_optimize,3),(aco,6)])
@pytest.mark.parametrize('cap',[1,7,19,20,21,29,30,31,73])
def test_contrato(alg,indice,cap):
    p = todos_los_problemas()[indice]
    objetivo = p.f
    def prohibida(x):
        raise AssertionError('No usar problema.f directamente')
    p.f = prohibida
    resultados = []
    for _ in range(2):
        evaluadas = []
        def f(x):
            evaluadas.append(x.copy())
            if p.tipo == 'tsp':
                assert sorted(x) == list(range(p.tamano))
            else:
                assert np.all((x>=p.bounds[0]) & (x<=p.bounds[1]))
            return objetivo(x)
        b = Budget(f,cap)
        x = alg(b,p,np.random.default_rng(42))
        assert b.used == cap == len(b.trace)
        assert objetivo(x) == pytest.approx(b.best)
        assert any(np.array_equal(x,y) for y in evaluadas)
        assert np.all(np.diff(b.trace)<=0)
        resultados.append((x,b.trace))
    np.testing.assert_array_equal(resultados[0][0],resultados[1][0])
    np.testing.assert_array_equal(resultados[0][1],resultados[1][1])


@pytest.mark.parametrize('alg,indice',[(pso,6),(abc_optimize,6),(aco,0)])
def test_no_aplica(alg,indice):
    p = todos_los_problemas()[indice]
    b = Budget(p.f,5)
    with pytest.raises(NotImplementedError):
        alg(b,p,np.random.default_rng(0))
    assert b.used == 0


def test_aco_distancias_cero():
    p = todos_los_problemas()[6]
    p.dist = np.zeros((p.tamano,p.tamano))
    b = Budget(lambda x: 0.0,41)
    x = aco(b,p,np.random.default_rng(0),rho=1)
    assert sorted(x) == list(range(p.tamano))
    assert b.used == 41 and b.best == 0


def test_pso_clamp_obligatorio():
    p = todos_los_problemas()[0]
    with pytest.raises(ValueError):
        pso(Budget(p.f,10),p,np.random.default_rng(0),clamp=False)
