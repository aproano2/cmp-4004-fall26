
import csv
from itertools import combinations_with_replacement
from pathlib import Path
from random import Random

from verificador import posicion_ganadora

SEMILLA = 42
CANTIDAD = 25

NIVELES = [
    ("1_Facil", 6, 8),
    ("2_Medio", 9, 11),
    ("3_Dificil", 12, 14),
    ("4_Muy_dificil", 15, 17),
]

rng = Random(SEMILLA)

raiz = Path(__file__).resolve().parents[1]
ruta = raiz / "data" / "posiciones.csv"
ruta.parent.mkdir(parents=True, exist_ok=True)

filas = []
contador = 1

for nivel, minimo, maximo in NIVELES:
    candidatos = [
        estado
        for estado in combinations_with_replacement(
            range(maximo + 1), 3
        )
        if minimo <= sum(estado) <= maximo
    ]

    seleccionadas = sorted(
        rng.sample(candidatos, CANTIDAD)
    )

    ganadoras = 0

    for estado in seleccionadas:
        filas.append({
            "id": f"N{contador:03d}",
            "nivel": nivel,
            "pila_0": estado[0],
            "pila_1": estado[1],
            "pila_2": estado[2],
        })

        ganadoras += int(posicion_ganadora(estado))
        contador += 1

    print(
        f"{nivel}: {len(seleccionadas)} posiciones | "
        f"{ganadoras} ganadoras | "
        f"{CANTIDAD - ganadoras} perdedoras"
    )

assert len(filas) == 100

assert len({
    (f["pila_0"], f["pila_1"], f["pila_2"])
    for f in filas
}) == 100

with ruta.open("w", encoding="utf-8", newline="") as archivo:
    escritor = csv.DictWriter(
        archivo,
        fieldnames=[
            "id", "nivel",
            "pila_0", "pila_1", "pila_2"
        ],
    )
    escritor.writeheader()
    escritor.writerows(filas)

print(f"Total: {len(filas)} posiciones")
print(f"Archivo generado: {ruta}")
