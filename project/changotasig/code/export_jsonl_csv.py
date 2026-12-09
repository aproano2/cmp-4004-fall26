#!/usr/bin/env python3
"""Exporta cualquier JSONL de resultados a CSV, solo con la biblioteca estándar.

Una columna por campo (la unión de los campos de todas las filas, en orden de
aparición). Los valores que son objetos o listas (plan, machine, ...) se
guardan como JSON. El JSONL original no se modifica y el CSV no se sobrescribe.

Uso, desde project/naranjo/:
    python code/export_jsonl_csv.py results/classical-pddl-evaluated.jsonl results/classical-pddl.csv
"""
import argparse
import csv
import json
from pathlib import Path


def read_rows(path):
    rows = []
    with path.open(encoding='utf-8') as f:
        for number, line in enumerate(f, 1):
            if not line.endswith('\n'):
                raise ValueError(f'línea {number}: fila final incompleta')
            row = json.loads(line)
            if not isinstance(row, dict):
                raise ValueError(f'línea {number}: se esperaba un objeto')
            rows.append(row)
    if not rows:
        raise ValueError('el archivo no tiene filas')
    return rows


def export(rows, path):
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open('x', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v
                             for k, v in row.items()})


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('input', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args(argv)
    rows = read_rows(args.input)
    export(rows, args.output)
    print(f'{len(rows)} filas -> {args.output}')


if __name__ == '__main__':
    main()
