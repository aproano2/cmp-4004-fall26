import csv
from pathlib import Path
import numpy as np
import pytest
from figuras import banda, cargar, generar, color

DATOS = Path(__file__).with_name('datos_prueba')


def test_banda_escalonada_sin_inventar_mejoras():
    x,q = banda([(np.array([1,3,5]),np.array([10,5,2])),
                 (np.array([2,4,5]),np.array([8,4,3]))])
    np.testing.assert_array_equal(x,[2,3,4,5])
    np.testing.assert_allclose(q[1],[9,6.5,4.5,2.5])


def test_figuras_completas(tmp_path):
    generar(DATOS,tmp_path,prueba=True)
    archivos = list(tmp_path.glob('*.png'))
    assert len(archivos) == 12
    assert all(p.stat().st_size > 10000 for p in archivos)
    assert color('desconocido') == color('desconocido')


def test_rechaza_final_duplicado(tmp_path):
    for nombre in ('finales.csv','trazas.csv'):
        (tmp_path/nombre).write_bytes((DATOS/nombre).read_bytes())
    with (tmp_path/'finales.csv').open('a',newline='',encoding='utf-8') as f:
        filas = list(csv.reader((DATOS/'finales.csv').open(encoding='utf-8')))
        csv.writer(f).writerow(filas[1])
    with pytest.raises(ValueError,match='duplicado'):
        cargar(tmp_path)
