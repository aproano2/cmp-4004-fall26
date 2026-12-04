import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def pytest_configure(config):
    # Mantener los artefactos temporales de las pruebas dentro de la entrega.
    if config.option.basetemp is None:
        config.option.basetemp = str(Path(__file__).resolve().parent / '.tmp')
