# HW3 · Optimization: comparación justa de metaheurísticas

**Equipo:** Daniel Salazar, Andretty Ochoa, Jalil Chano · CMP-4004

Todos los números salen de `results/*.csv` vía [`results/resumen.md`](results/resumen.md); reproducción en [`README.md`](README.md).

## 1. Qué comparamos y cómo

**Algoritmos (5).** GA y SA, escritos desde cero por Andretty; PSO, ABC y ACO, adaptados por Jalil del studio de la semana 11 a una firma común `algoritmo(budget, problema, rng)`.

**Problemas.** Rastrigin y Rosenbrock en dimensión 2, 10 y 30 (dominio [-5.12, 5.12]^d), y TSP euclidiano con 20, 30 y 50 ciudades (puntos uniformes en [0, 100]², semilla 20250806). Para el escalado, TSP con 20, 30, 50 y 100 ciudades y 10 instancias nuevas por tamaño.

**Protocolo.**
- **Presupuesto igual en evaluaciones**, con el `Budget` de la semana 11 sin cambios: **10 000 × dimensión** en continuo (regla CEC) y **1 000 × ciudades** en TSP. Toda candidata puntuada cuenta, aunque se pudiera calcular por diferencia.
- **10 semillas** (0 a 9) por configuración. Reportamos mediana con IQR (media ± desviación en `resumen.md`) y comparamos con Mann-Whitney de dos colas.
- **Hiperparámetros fijados antes de correr:** los del studio para PSO, ABC y ACO; los elegidos a priori para GA y SA.
- **Baselines:** búsqueda aleatoria en todo; hill climbing con reinicios en continuo; vecino más cercano + 2-opt en TSP.
- **Cada corrida verifica** que gastó todo su presupuesto y que su solución es válida y coincide con el mejor valor del `Budget` (258 pruebas).

## 2. Resultados

Mediana de 10 semillas; en negrita, la mejor de cada fila; "—" = no aplica.

| problema | GA | SA | PSO | ABC | ACO | aleatoria | hill climbing | NN + 2-opt |
|---|---|---|---|---|---|---|---|---|
| Rastrigin 2 | **0** | 0.0548 | **0** | **0** | — | 0.201 | 1.6e-10 | — |
| Rastrigin 10 | 4.3e-14 | 34.6 | 2.49 | **0** | — | 57.2 | 12.4 | — |
| Rastrigin 30 | 9.1 | 249.4 | 31.8 | **9.0e-11** | — | 308.2 | 111.9 | — |
| Rosenbrock 2 | 0.00168 | 0.00425 | **4.1e-27** | 0.00241 | — | 0.00882 | 1.0e-10 | — |
| Rosenbrock 10 | 5.46 | 114.0 | 1.51 | 0.0892 | — | 1392.2 | **0.00104** | — |
| Rosenbrock 30 | 58.7 | 3170.6 | 19.5 | 1.18 | — | 6.48e+04 | **0.0201** | — |
| TSP 20 | 371.4 | **368.8** | — | — | **368.8** | 662.1 | — | **368.8** |
| TSP 30 | 487.4 | **473.9** | — | — | 475.9 | 1042.3 | — | **473.9** |
| TSP 50 | 628.1 | 586.0 | — | — | **576.2** | 1961.8 | — | **576.2** |

Figuras en `fig/`: convergencia (mediana e IQR, eje x = evaluaciones), escalado, cajas, heatmaps y brazo LLM.

### Lo más importante: una baseline "tonta" le gana a todas las metaheurísticas en Rosenbrock

**En Rosenbrock 10 y 30, el hill climbing con reinicios es el mejor método** (mediana 0.00104 y 0.0201), entre 60 y 85 veces mejor que el mejor bioinspirado, ABC (0.0892 y 1.18; Mann-Whitney p = 0.021 y 0.026). En TSP, **el vecino más cercano + 2-opt empata en mediana con el mejor** en los tres tamaños (368.8, 473.9 y 576.2) en 0.4 s por corrida, contra 25 s de ACO. Solo en TSP 50 ACO es más constante: 576.2 en 10 de 10 semillas, contra 7 de 10 (p = 0.002).

La **búsqueda aleatoria** quedó última en los 9 problemas: las metaheurísticas sí aprovechan la estructura, pero no siempre superan a una búsqueda local con buen paso.

### Escalado: 4 tamaños × 10 instancias

Brecha mediana (%) contra el mejor tour visto por instancia (`results/escalado.csv`, `fig/escalado_tsp.png`); las tres últimas filas no hacen búsqueda.

| método | n = 20 | n = 30 | n = 50 | n = 100 | s por corrida (n = 100) |
|---|---|---|---|---|---|
| ACO | 0.0 | 0.1 | 0.5 | 1.0 | 271 |
| NN + 2-opt | 0.0 | 0.0 | 0.6 | 1.0 | 1.9 |
| SA | 0.0 | 0.1 | 1.4 | 2.9 | 3.1 |
| GA | 2.6 | 3.3 | 11.6 | 26.1 | 5.6 |
| pesos del GA paramétrico | 10.2 | 9.6 | 7.1 | 7.9 | 0.2 |
| mejor programa del LLM | 10.0 | 14.4 | 18.6 | 20.0 | 0.3 |
| vecino más cercano | 12.3 | 16.9 | 24.7 | 21.9 | 0.03 |

ACO y NN + 2-opt se degradan por la misma curva suave, pero NN + 2-opt tarda 140 veces menos. **El GA se cae**: a n = 100 queda peor que el vecino más cercano sin búsqueda.

## 3. Estudio de hiperparámetros (GA)

Grilla población {20, 50, 100, 200} × probabilidad de mutación {0.01, 0.05, 0.1, 0.2}, 5 semillas, en Rastrigin 10 y TSP 30 (`results/hiper_ga*`, `fig/hiper_ga_*.png`).

- **La mutación es el parámetro que importa.** Un ANOVA de dos vías sobre log10(f) le atribuye el 69 % de la varianza en Rastrigin y el 46 % en TSP; a la población, el 2 % y el 6 %. En Rastrigin conviene mutar poco (pmut ≤ 0.05); en TSP es al revés: pmut = 0.01 es lo peor (560 a 572), porque sin la inversión OX no deshace cruces de aristas.
- **La población importa poco, y a través de la mutación** (interacción: 25 % en Rastrigin). Con mutación alta, más población empeora porque hay menos generaciones. En TSP el ruido entre semillas explica el 35 %.
- El default (50, 0.05) está entre los mejores en Rastrigin, pero en TSP 30 da 498 contra 473.9 de la mejor celda: **el GA principal está subestimado en TSP** (sección 7).

## 4. Brazo LLM (opción A, estilo FunSearch)

**Por qué A.** B solo afina un algoritmo que ya entendemos y C no alcanza solo. A es la única que puede producir una heurística nueva y legible, y nos obliga a construir un evaluador seguro y a definir presupuesto igual.

**Montaje.** El LLM escribe `prioridad(actual, candidata, dist, sin_visitar, inicio)` y el tour elige siempre la candidata de mayor prioridad; se parte del vecino más cercano. El evaluador corre cada programa en un proceso aparte (tiempo límite, filtro de AST) sobre 5 instancias de entrenamiento (n = 30) y construye cada tour dos veces con distinto azar para detectar heurísticas aleatorias. Las dos mejores versiones entran al prompt de la ronda siguiente (5 llamadas por ronda). Comparamos con el **GA de Andretty sobre 3 pesos** de una heurística paramétrica que contiene al vecino más cercano (distancia al inicio, media y mínima a las no visitadas), y con **búsqueda aleatoria** de esos pesos.

**Qué significa "presupuesto igual".** Una llamada al LLM no es una evaluación de la función. Nuestra unidad es **una heurística candidata puntuada por el mismo evaluador en las mismas 5 instancias**: 40 por corrida en los tres brazos (en el LLM, el vecino más cercano más 39 llamadas). Iguala lo que cada brazo puede *aprender del evaluador*, que es lo que se compara, y una llamada fallida gasta su lugar como un candidato malo del GA. No iguala el cómputo, que va aparte: **226 000 tokens y 65 min de generación**, contra segundos del GA. 10 semillas; validación en 10 instancias no vistas de n = 50.

| brazo (mediana de 10) | entrenamiento | validación n=50 | TSP 50 |
|---|---|---|---|
| LLM (FunSearch) | 541.9 | 683.5 | 718.0 |
| GA sobre pesos | 481.2 | 639.8 | 617.1 |
| aleatoria sobre pesos | 478.4 | 629.3 | 613.6 |
| vecino más cercano | 541.9 | 683.5 | 718.0 |

**El LLM no mejoró al vecino más cercano en 9 de 10 corridas.** Solo 5 de los 324 programas válidos lo superaron, todos en la semilla 7. Los brazos paramétricos mejoran 11 % en entrenamiento y 7 % en validación; el GA no supera a la búsqueda aleatoria (con población 5 hace apenas 8 generaciones).

**Compilación y caídas (390 programas, ninguno descartado, `fig/llm_estados.png`):** 83.1 % válidos; 6.7 % salida inválida (`inf`, `nan`); 6.4 % caídas al ejecutar (`max()` vacío, índices fuera de rango); 2.8 % no compilan; 0.5 % usan azar; 0.3 % import prohibido; 0.3 % error 500 de Ollama tras 4 reintentos.

**Interpretabilidad.** El mejor programa del LLM (semilla 7) puntúa cada candidata *c* con el mayor "desvío" max_x [d(a,x) + d(x,c) − d(a,c)] sobre las no visitadas *x*. Se lee línea por línea, pero no sabemos explicar por qué funcionaría, y su comentario dice "maximum reduction" aunque calcula otra cosa. **Generaliza poco**: en las 40 instancias del escalado mejora al vecino más cercano (20.0 % contra 21.9 % a n = 100), pero queda lejos de los pesos (7.9 %). **El vector de pesos sí se explica**: el peso de la distancia media a las no visitadas es negativo en 19 de 20 corridas, es decir, conviene **visitar primero las ciudades alejadas del resto** para no dejarlas aisladas al final, el defecto conocido del vecino más cercano. Con un modelo de 3B la ventaja de interpretabilidad de FunSearch no apareció: el código es legible, pero un peso explicó más que el programa.

## 5. Duel Scorecard

**Clásico:** mejor método sin LLM por problema. **LLM:** heurística evolucionada por qwen2.5:3b. **Híbrido:** LLM más nuestro evaluador.

| Eje | Clásico (mejor sin LLM) | LLM (heurística evolucionada) | Híbrido (LLM + evaluador) | Evidencia |
|---|---|---|---|---|
| Corrección | Éxito 10/10 en 4 de 6 continuos y en los 3 TSP | No supera a los pesos paramétricos | 100 % de tours válidos | `resumen.md` |
| Garantía | Ninguna; el 2-opt da un óptimo local | Ninguna | Tour válido garantizado; calidad, ninguna | — |
| Costo | Igual en evaluaciones; CPU de 0.4 s (2-opt) a 25 s (ACO) por corrida | 22 600 tokens y 392 s por corrida | Lo mismo más 40 evaluaciones de heurísticas | `llm_costos.csv` |
| Latencia | Mediana 0.4–25 s; p95 hasta 73 s (ACO) | 4.2 s por llamada (mediana) | ~7 min por corrida | `resumen.md` |
| Reproducibilidad | Misma semilla, mismo resultado (pruebas) | Idéntico con semilla fija y caché; 9 de 10 semillas acaban en el mismo programa | Ídem | `.llm_cache/` |
| Escalado | TSP, 4 tamaños × 10 instancias: NN + 2-opt y ACO llegan a 1 % a n = 100; el GA cae a 26 % | Mejor programa: 20 % a n = 100, apenas mejor que el vecino más cercano | — | `fig/escalado_tsp.png` |
| Interpretabilidad | Pesos legibles: "visita primero las ciudades alejadas" | Código legible, lógica poco explicable | — | sección 4 |
| Modo de falla | Estancamiento en óptimos locales (Rastrigin 30: SA, HC, PSO) | 16.9 % de programas inválidos | Cada falla queda como un estado | `fig/llm_estados.png` |

## 6. No Free Lunch: qué algoritmo sirvió para qué estructura

- **Rastrigin es multimodal pero separable**, y gana **ABC**, el único que llega a ~0 en dimensión 30. Su operador cambia **una coordenada por vez**, que en una función separable equivale a optimizar cada una aparte. Para comprobarlo **rotamos Rastrigin** con una matriz ortogonal fija (dim 10, 100 000 evaluaciones, 10 semillas, `results/rotacion.csv`), que conserva multimodalidad y óptimo pero acopla las coordenadas. **ABC pasa de 0 a 23.6** y el GA (BLX-α y mutación por gen) de 4.3e-14 a 9.45; SA, hill climbing y la búsqueda aleatoria, que se mueven igual en todas direcciones, casi no cambian. **La ventaja de ABC venía de la separabilidad, no de las abejas.** Como control, **desplazamos** el óptimo lejos del centro sin rotar: ABC sigue en 0 y el GA en 1e-13, así que no era un sesgo hacia el centro.
- **Rosenbrock es unimodal, no separable, con un valle curvo y angosto.** No hay óptimos locales que escapar; hace falta refinar el paso. Gana el **hill climbing que reduce el paso a la mitad** al estancarse (y PSO, con inercia decreciente, en dimensión 2). GA y SA, con paso fijo, quedan lejos del fondo.
- **TSP es discreto y su estructura está en las aristas.** Ganan **2-opt** (cambia dos aristas) y **ACO**, cuya feromona es una memoria sobre aristas, con la visibilidad 1/d como sesgo hacia vecinos cercanos. El GA con OX conserva el **orden** más que las aristas, y por eso se cae al crecer n.

## 7. Dónde pudimos ser injustos

1. **Presupuesto igual en evaluaciones no es igual cómputo.** Con las mismas evaluaciones, ACO usa 25 s y NN + 2-opt 0.4 s (271 s contra 1.9 s a n = 100). No se cobra el trabajo de ACO para construir cada tour, ni la matriz de distancias que usa el vecino más cercano.
2. **No ajustamos a todos por igual.** PSO, ABC y ACO usan defaults ya ajustados por el profesor para el studio; los de GA y SA los elegimos nosotros. SA usa un paso fijo de 0.1 × dominio, demasiado grande en dimensión 30. El estudio muestra que el default del GA está lejos de lo mejor en TSP; no lo cambiamos para no darle un ajuste que los demás no tuvieron, así que su resultado en TSP es una cota pesimista.
3. **Las baselines tuvieron una oportunidad justa, quizá más.** Nuestro hill climbing reduce el paso al estancarse; uno de paso fijo habría quedado mucho peor en Rosenbrock. Lo fijamos antes de correr para no pelear contra un hombre de paja.
4. **Instancias.** La tabla principal usa una instancia TSP por tamaño (el escalado con 10 por tamaño confirma el orden), y en TSP medimos contra el mejor tour visto, no contra el óptimo.
5. **Brazo LLM:** igualamos candidatos, no cómputo, y el LLM gastó órdenes de magnitud más. A su favor: solo 40 candidatos y un modelo de 3B, cuando FunSearch usa millones de muestras. El GA paramétrico usa población 5 para alcanzar a hacer generaciones, y los rasgos de la heurística paramétrica los elegimos nosotros, lo que favorece a ese brazo.

## 8. ¿Las metáforas biológicas valieron la pena?

Con nuestros datos, **no como explicación**. ABC ganó en Rastrigin porque mueve una coordenada por vez, y al rotar el problema perdió la ventaja aunque las "abejas" fueran las mismas. ACO empató con lo mejor en TSP porque su memoria es una matriz sobre aristas, que coincide con la estructura del problema; pero NN + 2-opt, que no imita a ningún animal, llega a la misma brecha 140 veces más rápido a n = 100. Lo que distingue a hormigas y abejas es **cómo guardan la memoria**: ACO, en feromona compartida sobre aristas que se evapora; ABC, en fuentes con contadores de intentos y reinicios. Esa memoria y el operador de movimiento predicen dónde gana cada uno; la metáfora no predice nada que no digan ya la separabilidad, la multimodalidad y la discreción del problema. Sirve para inventar y recordar los algoritmos, no para explicar los resultados.
