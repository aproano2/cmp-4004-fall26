"""Grilla GA separada de los defaults de la comparación principal.

python code/estudio_hiper.py ejecuta 16 configuraciones x 5 semillas x 2 problemas.
--solo-figuras regenera tabla y heatmaps del CSV existente.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import platform
import numpy as np
from alg_ga import ga, DEFAULTS

try:
    from budget import Budget
except ModuleNotFoundError as exc:
    if exc.name != 'budget':
        raise
    from _soporte_local import Budget
try:
    from problemas import todos_los_problemas
    ORIGEN = 'problemas.py de integración'
except ModuleNotFoundError as exc:
    if exc.name != 'problemas':
        raise
    from _soporte_local import todos_los_problemas
    ORIGEN = '_soporte_local.py provisional; confirmar instancias con Daniel'

RAIZ = Path(__file__).resolve().parents[1]
POPS = (20, 50, 100, 200)
PMUTS = (0.01, 0.05, 0.1, 0.2)
CAMPOS = ('problema','tamano','pop','pmut','semilla','mejor_valor')


def resumir(csv_path, fig_dir, tabla_path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    with Path(csv_path).open(encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    fig_dir = Path(fig_dir)
    fig_dir.mkdir(parents=True, exist_ok=True)
    texto = ['# Estudio de hiperparámetros del GA', '',
             'Mediana [Q1, Q3] de 5 semillas. Menor es mejor. Grilla separada de la corrida principal.', '']
    for nombre, tam in (('rastrigin',10), ('tsp',30)):
        matriz, iqrs = np.zeros((4,4)), np.zeros((4,4))
        texto += [f'## {nombre} {tam}', '', '| pop / pmut | 0.01 | 0.05 | 0.1 | 0.2 |',
                  '|---|---|---|---|---|']
        for i, pop in enumerate(POPS):
            celdas = []
            for j, pmut in enumerate(PMUTS):
                sub = [r for r in rows if r['problema']==nombre and int(r['tamano'])==tam
                       and int(r['pop'])==pop and float(r['pmut'])==pmut]
                if sorted(int(r['semilla']) for r in sub) != list(range(5)):
                    raise ValueError(f'Grilla incompleta/duplicada: {nombre}, {pop}, {pmut}')
                q1, med, q3 = np.quantile([float(r['mejor_valor']) for r in sub], [.25,.5,.75])
                matriz[i,j], iqrs[i,j] = med, q3-q1
                celdas.append(f'{med:.4g} [{q1:.4g}, {q3:.4g}]')
            texto.append('| '+str(pop)+' | '+' | '.join(celdas)+' |')
        efecto_pop = np.ptp(np.median(matriz, axis=1))
        efecto_pmut = np.ptp(np.median(matriz, axis=0))
        ruido = np.median(iqrs)
        ganador = np.unravel_index(matriz.argmin(), matriz.shape)
        lectura = []
        for parametro, efecto in (('pop',efecto_pop),('pmut',efecto_pmut)):
            if efecto > ruido:
                lectura.append(f'{parametro} mostró una variación mayor que el IQR típico entre semillas')
            else:
                lectura.append(f'Para {parametro}, el efecto marginal no superó la dispersión típica entre semillas; no hay evidencia descriptiva clara de importancia con estas 5 semillas')
        texto += ['', f'Variación descriptiva de medianas marginales: pop={efecto_pop:.3f}; '
                  f'pmut={efecto_pmut:.3f}. IQR mediano entre semillas={ruido:.3f}. '
                  f'La variación mayor corresponde a {"pop" if efecto_pop >= efecto_pmut else "pmut"}. '
                  f'El mínimo de la grilla fue pop={POPS[ganador[0]]}, pmut={PMUTS[ganador[1]]} '
                  f'(mediana {matriz[ganador]:.4g}). '
                  + '; '.join(lectura) + '. '
                  +
                  'Estas magnitudes describen sensibilidad y dispersión; no son una prueba de significancia '
                  'ni permiten concluir que un parámetro no importa. No se cambian los defaults con estos resultados.', '']
        fig, ax = plt.subplots(figsize=(8,5))
        im = ax.imshow(matriz, cmap='viridis_r', aspect='auto')
        ax.set(xticks=range(4), xticklabels=PMUTS, yticks=range(4), yticklabels=POPS,
               xlabel='Probabilidad de mutación', ylabel='Población',
               title=f'GA · {nombre} {tam} · mediana de 5 semillas')
        for i in range(4):
            for j in range(4):
                rgba = im.cmap(im.norm(matriz[i,j]))
                luminancia = np.dot(rgba[:3], [.2126,.7152,.0722])
                ax.text(j,i,f'{matriz[i,j]:.3g}',ha='center',va='center',
                        color='black' if luminancia>.5 else 'white')
        fig.colorbar(im, ax=ax, label='Mejor valor final (menor es mejor)')
        fig.tight_layout()
        fig.savefig(fig_dir/f'hiper_ga_{nombre}{tam}.png', dpi=170)
        plt.close(fig)
    Path(tabla_path).write_text('\n'.join(texto)+'\n', encoding='utf-8')


def ejecutar(destino=RAIZ):
    destino = Path(destino)
    resultados = destino/'results'
    resultados.mkdir(parents=True, exist_ok=True)
    csv_path = resultados/'hiper_ga.csv'
    problemas = [p for p in todos_los_problemas() if (p.nombre,p.tamano) in
                 (('rastrigin',10),('tsp',30))]
    if len(problemas) != 2:
        raise ValueError('Se necesitan Rastrigin 10 y TSP 30')
    metadata = {'origen_problemas': ORIGEN, 'python': platform.python_version(),
                'numpy': np.__version__, 'defaults': DEFAULTS, 'semillas': list(range(5)),
                'pop': POPS, 'pmut': PMUTS, 'problemas': []}
    for p in problemas:
        metadata['problemas'].append(dict(nombre=p.nombre, tamano=p.tamano,
            presupuesto=p.presupuesto,
            dist_sha256=hashlib.sha256(p.dist.tobytes()).hexdigest() if p.dist is not None else None))
    (resultados/'hiper_ga_metadata.json').write_text(json.dumps(metadata,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    with csv_path.open('w',encoding='utf-8',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=CAMPOS)
        writer.writeheader()
        corrida = 0
        for p in problemas:
            for pop in POPS:
                for pmut in PMUTS:
                    for semilla in range(5):
                        budget = Budget(p.f, p.presupuesto)
                        solucion = ga(budget,p,np.random.default_rng(semilla),pop=pop,pmut=pmut)
                        if budget.used != p.presupuesto or solucion is None:
                            raise RuntimeError('El GA no cumplió el presupuesto')
                        writer.writerow(dict(problema=p.nombre,tamano=p.tamano,pop=pop,
                            pmut=pmut,semilla=semilla,mejor_valor=budget.best))
                        f.flush()
                        corrida += 1
                        print(f'{corrida}/160 {p.nombre} pop={pop} pmut={pmut} semilla={semilla}: {budget.best:.6g}',flush=True)
    resumir(csv_path,destino/'fig',resultados/'hiper_ga_tabla.md')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--solo-figuras',action='store_true')
    parser.add_argument('--destino',type=Path,default=RAIZ)
    args = parser.parse_args()
    if args.solo_figuras:
        resumir(args.destino/'results/hiper_ga.csv',args.destino/'fig',args.destino/'results/hiper_ga_tabla.md')
    else:
        ejecutar(args.destino)
