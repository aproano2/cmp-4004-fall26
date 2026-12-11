"""El evaluador del brazo LLM clasifica cada fallo y no se deja engañar."""
import evaluador_heuristicas as ev


def test_vecino_cercano_ok():
    assert ev.evaluar(ev.CODIGO_NN)[0] == "ok"


def test_clasifica_fallos():
    casos = {
        None: "sin_codigo",
        "def prioridad(a, c, d, s, i)\n    return 1": "error_sintaxis",
        "import os\ndef prioridad(a, c, d, s, i):\n    return 0": "rechazado",
        "def prioridad(a, c, d, s, i):\n    return 1 / 0": "error_ejecucion",
        "def prioridad(a, c, d, s, i):\n    return float('nan')": "salida_invalida",
        "import numpy as np\ndef prioridad(a, c, d, s, i):\n    return np.random.random()": "no_determinista",
    }
    for codigo, esperado in casos.items():
        assert ev.evaluar(codigo)[0] == esperado, codigo


def test_tiempo_agotado():
    assert ev.evaluar("def prioridad(a, c, d, s, i):\n    while True:\n        pass", timeout=3)[0] == "tiempo_agotado"
