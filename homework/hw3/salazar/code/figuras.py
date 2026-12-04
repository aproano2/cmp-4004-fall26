"""Figuras desde CSV, sin pandas. Rutas independientes del directorio actual.

python code/figuras.py
python code/figuras.py --datos code/tests/datos_prueba --salida code/tests/fig_prueba --prueba

LLM: results/llm_costos.csv con ronda,tokens,tiempo_s (una fila por llamada;
se suman las llamadas de cada ronda). Otros nombres pueden pasarse con --llm.
No mezcla el presupuesto de heurísticas LLM con evaluaciones de soluciones.
"""
import argparse
import csv
import hashlib
from collections import defaultdict
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

RAIZ = Path(__file__).resolve().parents[1]
COLORES = {'ga':'#0072B2','sa':'#E69F00','pso':'#009E73','abc':'#CC79A7',
           'aco':'#D55E00','aleatoria':'#777777','random_search':'#777777',
           'busqueda_aleatoria':'#777777','hill_climbing':'#332288',
           'hc':'#332288','nn_2opt':'#882255','vecino_2opt':'#882255',
           'llm':'#56B4E9'}
BASELINES = {'aleatoria','random_search','busqueda_aleatoria','hill_climbing',
             'hc','nn_2opt','vecino_2opt','heuristica','hill_climbing_reinicios',
             'vecino_cercano_2opt'}
PROBLEMAS = [(p,n) for p in ('rastrigin','rosenbrock') for n in (2,10,30)]+[('tsp',n) for n in (20,30,50)]


def color(alg):
    if alg in COLORES:
        return COLORES[alg]
    indice = int(hashlib.sha256(alg.encode()).hexdigest()[:8],16)%20
    return plt.get_cmap('tab20')(indice)


def leer(path, campos):
    with Path(path).open(encoding='utf-8-sig',newline='') as f:
        reader = csv.DictReader(f,skipinitialspace=True)
        if not set(campos).issubset(reader.fieldnames or []):
            raise ValueError(f'{path}: faltan columnas {sorted(set(campos)-set(reader.fieldnames or []))}')
        return list(reader)


def entero_csv(r, campo):
    n = int(r[campo])
    if n < 0:
        raise ValueError(f'{campo} negativo')
    return n


def finito(r, campo):
    valor = float(r[campo])
    if not np.isfinite(valor):
        raise ValueError(f'{campo} no finito')
    return valor


def cargar(datos):
    datos = Path(datos)
    finales = leer(datos/'finales.csv',('algoritmo','problema','tamano','semilla',
                   'presupuesto','evals_usadas','mejor_valor','tiempo_s','params'))
    trazas = leer(datos/'trazas.csv',('algoritmo','problema','tamano','semilla','eval','mejor_hasta_ahora'))
    grupos, indice = defaultdict(dict), {}
    for r in finales:
        clave = (r['problema'],entero_csv(r,'tamano'),r['algoritmo'])
        semilla = entero_csv(r,'semilla')
        identidad = (*clave,semilla)
        if identidad in indice:
            raise ValueError(f'Final duplicado: {identidad}')
        presupuesto = entero_csv(r,'presupuesto')
        if presupuesto <= 0 or entero_csv(r,'evals_usadas') != presupuesto:
            raise ValueError(f'Presupuesto incumplido: {identidad}')
        if finito(r,'tiempo_s') < 0:
            raise ValueError('tiempo_s negativo')
        indice[identidad] = (presupuesto,finito(r,'mejor_valor'))
        grupos[clave][semilla] = indice[identidad][1]
    por_corrida = defaultdict(list)
    for r in trazas:
        identidad = (r['problema'],entero_csv(r,'tamano'),r['algoritmo'],entero_csv(r,'semilla'))
        if identidad not in indice:
            raise ValueError(f'Traza sin resultado final: {identidad}')
        por_corrida[identidad].append((entero_csv(r,'eval'),finito(r,'mejor_hasta_ahora')))
    for identidad,(cap,valor) in indice.items():
        puntos = sorted(por_corrida[identidad])
        if not puntos:
            raise ValueError(f'Falta traza: {identidad}')
        x,y = np.asarray(puntos).T
        if x[0]<1 or x[-1]!=cap or np.any(np.diff(x)<=0) or np.any(np.diff(y)>1e-10):
            raise ValueError(f'Traza inválida: {identidad}')
        if not np.isclose(y[-1],valor,rtol=1e-9,atol=1e-10):
            raise ValueError(f'Traza/final inconsistentes: {identidad}')
        por_corrida[identidad] = (x,y)
    for clave,semillas in grupos.items():
        if sorted(semillas) != list(range(10)):
            raise ValueError(f'Se necesitan exactamente semillas 0..9: {clave}')
    for problema,tamano in PROBLEMAS:
        caps = {v[0] for k,v in indice.items() if k[:2]==(problema,tamano)}
        if len(caps)!=1:
            raise ValueError(f'Problema ausente o presupuestos diferentes: {problema} {tamano}')
    return grupos,por_corrida


def banda(trazas):
    """Best-so-far escalonado; no interpola mejoras ni extrapola hacia atrás."""
    inicio = max(x[0] for x,y in trazas)
    fin = min(x[-1] for x,y in trazas)
    rejilla = np.unique(np.concatenate([x[(x>=inicio)&(x<=fin)] for x,y in trazas]))
    matriz = np.array([y[np.searchsorted(x,rejilla,side='right')-1] for x,y in trazas])
    return rejilla,np.quantile(matriz,[.25,.5,.75],axis=0)


def guardar(fig,path,prueba=False):
    if prueba:
        fig.suptitle('DATOS SINTÉTICOS · solo prueba de figuras',fontsize=11,color='#9C2525')
    fig.tight_layout(rect=(0,0,1,.95) if prueba else (0,0,1,1))
    fig.savefig(path,dpi=170)
    plt.close(fig)


def costo_llm(path,salida,prueba=False):
    rows = leer(path,('ronda','tokens','tiempo_s'))
    rondas = defaultdict(lambda: np.zeros(2))
    if not rows:
        raise ValueError('CSV LLM vacío')
    for r in rows:
        tokens,tiempo = finito(r,'tokens'),finito(r,'tiempo_s')
        if tokens < 0 or tiempo < 0 or tokens != int(tokens):
            raise ValueError('Costo LLM inválido')
        rondas[entero_csv(r,'ronda')] += (tokens,tiempo)
    x = sorted(rondas)
    fig,axes = plt.subplots(1,2,figsize=(10,4))
    for j,(ax,label) in enumerate(zip(axes,('Tokens totales','Tiempo (s)'))):
        ax.bar(x,[rondas[k][j] for k in x],color=COLORES['llm'])
        ax.set(xlabel='Ronda',ylabel=label,title=f'Costo LLM por ronda · {label}')
        ax.set_xticks(x)
    guardar(fig,Path(salida)/'llm_costo.png',prueba)


def generar(datos=RAIZ/'results',salida=RAIZ/'fig',llm=None,prueba=False):
    datos,salida = Path(datos),Path(salida)
    grupos,trazas = cargar(datos)
    salida.mkdir(parents=True,exist_ok=True)
    for nombre,tamano in PROBLEMAS:
        fig,ax = plt.subplots(figsize=(9,5))
        ceros = False
        for clave in sorted(grupos):
            if clave[:2] != (nombre,tamano):
                continue
            alg = clave[2]
            x,cuantiles = banda([trazas[(*clave,s)] for s in range(10)])
            if nombre != 'tsp':
                if np.any(cuantiles < -1e-10):
                    raise ValueError('Benchmark continuo no debe ser negativo')
                if np.any(cuantiles <= 0):
                    ceros = True
                    cuantiles = np.maximum(cuantiles,1e-12)
            ax.step(x,cuantiles[1],where='post',label=alg,color=color(alg),
                    linestyle=':' if alg in BASELINES else '-')
            ax.fill_between(x,cuantiles[0],cuantiles[2],step='post',color=color(alg),alpha=.17)
        if nombre != 'tsp':
            ax.set_yscale('log')
        ax.set(xlabel='Evaluaciones de la función objetivo',ylabel='Mejor valor hasta ahora',
               title=f'{nombre.capitalize()} · tamaño {tamano} · mediana e IQR (10 semillas)'+
               ('\nCeros representados en 1e-12' if ceros else ''))
        ax.grid(alpha=.2)
        ax.legend(fontsize=8,ncol=2)
        guardar(fig,salida/f'convergencia_{nombre}_{tamano}.png',prueba)
    fig,axes = plt.subplots(1,3,figsize=(15,4.6))
    for ax,nombre in zip(axes,('rastrigin','rosenbrock','tsp')):
        for alg in sorted({k[2] for k in grupos if k[0]==nombre}):
            tamanos = sorted(k[1] for k in grupos if k[0]==nombre and k[2]==alg)
            valores = [np.median(list(grupos[(nombre,n,alg)].values())) for n in tamanos]
            if nombre != 'tsp':
                valores = np.maximum(valores,1e-12)  # ceros en 1e-12 (escala log)
            ax.plot(tamanos,valores,marker='o',label=alg,color=color(alg),
                    linestyle=':' if alg in BASELINES else '-')
        if nombre != 'tsp':
            ax.set_yscale('log')  # Daniel: en lineal no se distinguen los mejores
        ax.set(title=nombre.capitalize(),xlabel='Tamaño',ylabel='Mediana del mejor valor final')
        ax.grid(alpha=.2)
        ax.legend(fontsize=7)
    guardar(fig,salida/'escalado.png',prueba)
    fig,axes = plt.subplots(1,3,figsize=(15,5))
    for ax,(nombre,tamano) in zip(axes,(('rastrigin',30),('rosenbrock',30),('tsp',50))):
        claves = sorted(k for k in grupos if k[:2]==(nombre,tamano))
        algs = [k[2] for k in claves]
        cajas = ax.boxplot([list(grupos[k].values()) for k in claves],tick_labels=algs,
                           patch_artist=True,showfliers=True)
        for caja,alg in zip(cajas['boxes'],algs):
            caja.set_facecolor(color(alg))
            caja.set_alpha(.65)
        ax.tick_params(axis='x',labelrotation=45)
        if nombre != 'tsp':
            ax.set_yscale('symlog',linthresh=1e-10)
        ax.set(title=f'{nombre.capitalize()} {tamano}',ylabel='Mejor valor final (10 semillas)')
        ax.grid(axis='y',alpha=.2)
    guardar(fig,salida/'caja_finales.png',prueba)
    llm_path = Path(llm) if llm is not None else datos/'llm_costos.csv'
    if llm_path.exists():
        costo_llm(llm_path,salida,prueba)
    else:
        print(f'Pendiente llm_costo.png: falta {llm_path}. No se inventaron costos.')
    # El estudio mantiene sus dos heatmaps y tabla bajo el mismo comando general.
    if (datos/'hiper_ga.csv').exists():
        from estudio_hiper import resumir
        resumir(datos/'hiper_ga.csv',salida,datos/'hiper_ga_tabla.md')
    return salida


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--datos',type=Path,default=RAIZ/'results')
    parser.add_argument('--salida',type=Path,default=RAIZ/'fig')
    parser.add_argument('--llm',type=Path)
    parser.add_argument('--prueba',action='store_true')
    args = parser.parse_args()
    try:
        generar(args.datos,args.salida,args.llm,args.prueba)
    except (FileNotFoundError,ValueError) as exc:
        parser.exit(1,f'No se pudieron generar las figuras: {exc}\n')
