"""Construye y ejecuta presentacion_hw3.ipynb (la presentación para la clase).

El notebook no vuelve a correr los experimentos (tardan): lee los CSV crudos de
results/, recalcula las tablas y muestra las figuras. Se ejecuta desde un kernel
limpio con: python code/construir_notebook.py
"""
from pathlib import Path

import nbformat as nbf
from nbclient import NotebookClient

RAIZ = Path(__file__).resolve().parents[1]
celdas = []


def md(s):
    celdas.append(nbf.v4.new_markdown_cell(s.strip()))


def code(s):
    celdas.append(nbf.v4.new_code_cell(s.strip()))


md("""
# HW3 · Optimization: ¿qué metaheurística sirve para qué problema?
**Equipo: Daniel Salazar, Andretty Ochoa y Jalil Chano · CMP-4004**

Comparamos cinco metaheurísticas (GA, SA, PSO, ABC, ACO) contra dos baselines, con **el mismo número de
evaluaciones**, 10 semillas y curvas con eje x = evaluaciones. Después le pedimos a un LLM local
(`qwen2.5:3b`) que escriba **código** de heurísticas para TSP y lo comparamos contra un GA sobre parámetros.

Este notebook **no vuelve a correr** los experimentos: lee los CSV crudos de `results/` y recalcula todo
lo que mostramos. El detalle está en [REPORT.md](REPORT.md).
""")

code("""
import csv, json
from collections import defaultdict, Counter
from pathlib import Path
import numpy as np
from IPython.display import Image, Markdown, display

RAIZ = Path.cwd()
RES, FIG = RAIZ / 'results', RAIZ / 'fig'
leer = lambda n: list(csv.DictReader(open(RES / n, encoding='utf-8')))
finales = leer('finales.csv')
print(len(finales), 'corridas;', 'presupuesto siempre agotado:',
      all(r['evals_usadas'] == r['presupuesto'] for r in finales))
""")

md("""
## 1. El protocolo

| Problema | Tamaños | Presupuesto (evaluaciones) |
|---|---|---|
| Rastrigin, Rosenbrock | dim 2, 10, 30 | 10 000 × dim (regla CEC) |
| TSP euclidiano | 20, 30, 50 ciudades | 1 000 × ciudades |

- Todas las evaluaciones pasan por el `Budget` de la semana 11, que no modificamos.
- Semillas 0 a 9; reportamos la mediana y el IQR.
- Los hiperparámetros se fijaron **antes** de correr.
- Baselines: búsqueda aleatoria, hill climbing con reinicios (continuo) y vecino más cercano + 2-opt (TSP).
""")

md("## 2. Resultados: mediana de 10 semillas")

code("""
g = defaultdict(list)
for r in finales:
    g[(r['problema'], int(r['tamano'])), r['algoritmo']].append(float(r['mejor_valor']))
orden = ['ga', 'sa', 'pso', 'abc', 'aco', 'aleatoria', 'hill_climbing', 'nn_2opt']
probs = sorted({k for k, _ in g})
def f(v):
    return f'{v:.1f}' if 100 <= abs(v) < 1e4 else ('0' if v == 0 else (f'{v:.3g}' if abs(v) >= 1e-3 else f'{v:.1e}'))
filas = ['| problema | ' + ' | '.join(orden) + ' |', '|---' * (len(orden) + 1) + '|']
for k in probs:
    meds = {a: np.median(g[k, a]) for a in orden if (k, a) in g}
    m0 = min(meds.values())
    filas.append(f'| {k[0]} {k[1]} | ' + ' | '.join(
        ('**' + f(meds[a]) + '**' if meds[a] <= m0 * (1 + 1e-9) else f(meds[a])) if a in meds else '—'
        for a in orden) + ' |')
display(Markdown('\\n'.join(filas)))
""")

md("""
**El hallazgo que destacamos:** en Rosenbrock 10 y 30, la baseline de **hill climbing con reinicios
le gana a las cinco metaheurísticas**. En TSP, el **vecino más cercano + 2-opt empata con el mejor** en los
tres tamaños, y es unas 60 veces más rápido que ACO. La búsqueda aleatoria sí queda última en todo.
""")

code("""
for n in ['convergencia_rastrigin_30.png', 'convergencia_rosenbrock_30.png', 'convergencia_tsp_50.png']:
    display(Image(filename=str(FIG / n), width=780))
""")

code("""
display(Image(filename=str(FIG / 'escalado.png'), width=900))
display(Image(filename=str(FIG / 'caja_finales.png'), width=900))
""")

md("""
### Escalado: TSP con 4 tamaños y 10 instancias por tamaño

La guía del Scorecard pide una curva, no un punto. ACO y NN + 2-opt se degradan suave (1 % a n = 100), pero
NN + 2-opt tarda 140 veces menos; el GA se cae y a n = 100 queda peor que el vecino más cercano sin búsqueda.
""")

code("""
display(Image(filename=str(FIG / 'escalado_tsp.png'), width=900))
""")

md("""
## 3. ¿Por qué gana ABC en Rastrigin? Rotamos el problema

ABC cambia **una coordenada por vez**, y Rastrigin es **separable**. Si rotamos el espacio, el problema
sigue igual de multimodal, pero deja de ser separable.
""")

code("""
rot = defaultdict(list)
for r in leer('rotacion.csv'):
    rot[r['algoritmo'], r['variante']].append(float(r['mejor_valor']))
filas = ['| método | original | rotada | desplazada |', '|---|---|---|---|']
for a in ['abc', 'ga', 'pso', 'sa', 'hill_climbing', 'aleatoria']:
    filas.append(f"| {a} | " + ' | '.join(f(np.median(rot[a, v])) for v in ('original', 'rotada', 'desplazada')) + ' |')
display(Markdown('\\n'.join(filas)))
""")

md("""
ABC pasa de 0 a más de 20, y el GA (que también opera por coordenada) empeora. Los métodos que se
mueven igual en todas las direcciones no cambian. **La ventaja era la separabilidad, no las abejas.**
Y al **desplazar** el óptimo lejos del centro (sin rotar) nada cambia: no era un sesgo hacia el centro.

## 4. Estudio de hiperparámetros del GA (Andretty)
""")

code("""
for n in ['hiper_ga_rastrigin10.png', 'hiper_ga_tsp30.png']:
    display(Image(filename=str(FIG / n), width=620))
""")

md("""
La **mutación** es lo que importa (ANOVA: 69 % de la varianza en Rastrigin, 46 % en TSP): en Rastrigin
conviene baja, y en TSP, alta. La población explica solo el 2 % y el 6 %. El default del GA está lejos de lo mejor en TSP, así que su resultado ahí es
una cota pesimista (lo discutimos en "dónde pudimos ser injustos").

## 5. Brazo LLM: el modelo escribe heurísticas para TSP

El LLM propone el código de `prioridad(actual, candidata, dist, sin_visitar, inicio)`. Nuestro evaluador
lo ejecuta en un proceso aparte, construye tours en 5 instancias de entrenamiento y le pone un puntaje.
Las dos mejores versiones van al prompt de la ronda siguiente.

**Presupuesto igual = 40 heuristicas candidatas** evaluadas por corrida, para el LLM, para un GA sobre
3 pesos numéricos y para una búsqueda aleatoria de esos pesos.
""")

code("""
comp = leer('llm_comparacion.csv')
filas = ['| brazo | entrenamiento | validación (n=50) | TSP 50 |', '|---|---|---|---|']
for b in ['funsearch_llm', 'ga_parametrico', 'aleatoria_parametrica', 'vecino_cercano']:
    v = [r for r in comp if r['brazo'] == b]
    med = lambda c: np.median([float(r[c]) for r in v])
    filas.append(f"| {b} | {med('entrenamiento'):.1f} | {med('validacion'):.1f} | {med('tsp50'):.1f} |")
display(Markdown('\\n'.join(filas)))
cand = [r for r in leer('llm_candidatos.csv') if r['llamada'] != '0']
c = Counter(r['estado'] for r in cand)
display(Markdown('**Estados de los programas generados:** ' + ', '.join(
    f'{e}: {k} ({100 * k / len(cand):.0f} %)' for e, k in c.most_common())))
tok = sum(int(r['tokens_entrada']) + int(r['tokens_salida']) for r in cand)
seg = sum(float(r['tiempo_s']) for r in cand)
print(f'Costo total: {tok} tokens y {seg / 60:.0f} min de generación para {len(cand)} llamadas')
""")

code("""
for n in ['llm_convergencia.png', 'llm_estados.png', 'llm_costo.png']:
    if (FIG / n).exists():
        display(Image(filename=str(FIG / n), width=820))
""")

md("### La mejor heurística que escribió el LLM")

code("""
progs = [json.loads(l) for l in open(RES / 'llm_mejores_programas.jsonl', encoding='utf-8')]
mejor = min((p for p in progs if p['brazo'] == 'funsearch_llm'), key=lambda p: p['entrenamiento'])
print(f"semilla {mejor['semilla']}: entrenamiento {mejor['entrenamiento']:.1f}, validación {mejor['validacion']:.1f}")
print(mejor['codigo'])
""")

md("""
## 6. Conclusiones

1. **No hay algoritmo ganador en general** (No Free Lunch): ABC en Rastrigin, que es separable; hill climbing
   con paso adaptativo en Rosenbrock, unimodal y con valle curvo; ACO, SA y 2-opt en TSP, que es discreto
   y cuya estructura está en las aristas.
2. **Las baselines importan:** una búsqueda local simple le gana a las cinco metaheurísticas en Rosenbrock, y
   el 2-opt empata con lo mejor en TSP, mucho más rápido.
3. **Las metáforas no explican los resultados;** lo que los explica es la estructura de la memoria y de los
   movimientos. Lo comprobamos con la rotación.
4. **El LLM no mejoró al vecino más cercano en 9 de 10 corridas.** El 83 % de sus programas fueron válidos,
   pero sus ideas no ayudaron. Un GA, o incluso una búsqueda al azar, sobre 3 pesos bien elegidos mejoró
   un 7-8 % en validación. Esos pesos se explican mejor que el código: conviene visitar primero las ciudades alejadas.
""")

nb = nbf.v4.new_notebook()
nb["cells"] = celdas
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
NotebookClient(nb, timeout=600, kernel_name="python3",
               resources={"metadata": {"path": str(RAIZ)}}).execute()
for c in nb.cells:  # sin marcas de hora de ejecución
    c.metadata.pop("execution", None)
nbf.write(nb, RAIZ / "presentacion_hw3.ipynb")
print("listo: presentacion_hw3.ipynb")
