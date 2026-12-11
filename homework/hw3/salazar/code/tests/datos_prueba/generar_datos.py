"""Genera CSV SINTÉTICOS para probar el dibujo; NO son resultados de algoritmos."""
import csv
from pathlib import Path


def generar(destino=Path(__file__).resolve().parent):
    destino = Path(destino)
    destino.mkdir(parents=True,exist_ok=True)
    finales,trazas = [],[]
    for nombre in ('rastrigin','rosenbrock','tsp'):
        for tam in ((20,30,50) if nombre=='tsp' else (2,10,30)):
            algs = ['ga','sa','aco','aleatoria','nn_2opt'] if nombre=='tsp' else ['ga','sa','pso','abc','aleatoria','hill_climbing']
            for a,alg in enumerate(algs):
                for semilla in range(10):
                    cap = 1000
                    valor = (a+1)*tam*(1+.04*semilla)
                    for ev in (10,250,500,750,1000):
                        y = valor*(1+3*(1-ev/cap)**2)
                        trazas.append((alg,nombre,tam,semilla,ev,y))
                    finales.append((alg,nombre,tam,semilla,cap,cap,valor,.1,'{}'))
    for nombre,campos,filas in (
        ('finales.csv','algoritmo,problema,tamano,semilla,presupuesto,evals_usadas,mejor_valor,tiempo_s,params',finales),
        ('trazas.csv','algoritmo,problema,tamano,semilla,eval,mejor_hasta_ahora',trazas),
        ('llm_costos.csv','ronda,tokens,tiempo_s',[(r,1000+100*r,2+r*.2) for r in range(1,6)])):
        with (destino/nombre).open('w',encoding='utf-8',newline='') as f:
            w = csv.writer(f)
            w.writerow(campos.split(','))
            w.writerows(filas)


if __name__ == '__main__':
    generar()
