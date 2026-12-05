import numpy as np
import pytest
from _soporte_local import todos_los_problemas
from estudio_hiper import Budget
from alg_ga import ga, ox
from alg_sa import sa


@pytest.mark.parametrize('alg',[ga,sa])
@pytest.mark.parametrize('indice',[0,3,6])
@pytest.mark.parametrize('cap',[1,7,49,50,51,107])
def test_contrato(alg,indice,cap):
    p = todos_los_problemas()[indice]
    # f directo queda prohibido: la única referencia ejecutable está en Budget.
    objetivo = p.f
    def prohibida(x):
        raise AssertionError('No usar problema.f directamente')
    p.f = prohibida
    ejecuciones = []
    for _ in range(2):
        evaluadas = []
        def f(x):
            evaluadas.append(x.copy())
            return objetivo(x)
        b = Budget(f,cap)
        x = alg(b,p,np.random.default_rng(19))
        assert b.used == cap == len(b.trace) == len(evaluadas)
        assert objetivo(x) == pytest.approx(b.best)
        assert any(np.array_equal(x,y) for y in evaluadas)
        assert np.all(np.diff(b.trace) <= 0)
        if p.tipo == 'continuo':
            assert isinstance(x,np.ndarray) and x.shape == (p.tamano,)
            assert np.all(np.isfinite(x))
            assert np.all((x >= p.bounds[0]) & (x <= p.bounds[1]))
        else:
            assert isinstance(x,list) and sorted(x) == list(range(p.tamano))
        ejecuciones.append((x,b.trace))
    np.testing.assert_array_equal(ejecuciones[0][0],ejecuciones[1][0])
    np.testing.assert_array_equal(ejecuciones[0][1],ejecuciones[1][1])


def test_ox_valido_y_segmento():
    a = list(range(12))
    b = a[::-1]
    for semilla in range(30):
        rng = np.random.default_rng(semilla)
        i,j = sorted(np.random.default_rng(semilla).choice(12,2,replace=False))
        c = ox(a,b,rng)
        assert sorted(c) == a
        assert c[i:j+1] == a[i:j+1]
        posiciones = list(range(j+1,12))+list(range(i))
        restantes = [b[k%12] for k in range(j+1,j+13) if b[k%12] not in a[i:j+1]]
        assert [c[k] for k in posiciones] == restantes


@pytest.mark.parametrize('alg,params',[(ga,{'pop':1}),(ga,{'pmut':2}),
                                     (sa,{'aceptacion':1}),(sa,{'calibracion':0})])
def test_parametros_invalidos(alg,params):
    p = todos_los_problemas()[0]
    b = Budget(p.f,20)
    with pytest.raises(ValueError):
        alg(b,p,np.random.default_rng(0),**params)
    assert b.used == 0
