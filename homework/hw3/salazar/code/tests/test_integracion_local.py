"""Comprobaciones sobre todos los tamaños y sobre el último candidato evaluado."""
import numpy as np
import pytest
from _soporte_local import todos_los_problemas
from estudio_hiper import Budget
from alg_ga import ga
from alg_sa import sa
from alg_pso import pso
from alg_abc import abc_optimize
from alg_aco import aco


@pytest.mark.parametrize('alg',[ga,sa,pso,abc_optimize,aco])
@pytest.mark.parametrize('indice',range(9))
def test_nueve_problemas(alg,indice):
    p = todos_los_problemas()[indice]
    b = Budget(p.f,103)
    no_aplica = (p.tipo=='tsp' and alg in (pso,abc_optimize)) or (p.tipo=='continuo' and alg is aco)
    if no_aplica:
        with pytest.raises(NotImplementedError):
            alg(b,p,np.random.default_rng(0))
        assert b.used == 0
    else:
        x = alg(b,p,np.random.default_rng(0))
        assert b.used == 103
        assert p.f(x) == pytest.approx(b.best)


@pytest.mark.parametrize('alg,indice,cap',[(ga,0,53),(ga,6,53),(sa,0,12),
    (sa,6,27),(pso,0,7),(pso,0,33),(abc_optimize,0,7),
    (abc_optimize,0,43),(aco,6,7),(aco,6,23)])
def test_mejora_en_ultima_evaluacion_parcial(alg,indice,cap):
    p = todos_los_problemas()[indice]
    candidatas = []
    def objetivo(x):
        candidatas.append(x.copy())
        # Objetivo de instrumentación, siempre mejora, no es un benchmark.
        return float(cap+1-len(candidatas))
    b = Budget(objetivo,cap)
    x = alg(b,p,np.random.default_rng(1))
    assert b.used == cap
    np.testing.assert_array_equal(x,candidatas[-1])
