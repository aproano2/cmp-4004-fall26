# HW3 · Optimization: comparación justa de metaheurísticas

**Equipo:** Daniel Salazar, Andretty Ochoa, Jalil Chano · CMP-4004

Todos los números salen de `results/*.csv` y están tabulados en [`results/resumen.md`](results/resumen.md), que genera `code/resumen.py`. Cómo reproducirlo: [`README.md`](README.md).

## 1. Qué comparamos y cómo

**Algoritmos (5).** GA y SA, escritos desde cero por Andretty; PSO, ABC y ACO, adaptados por Jalil del studio de la semana 11 a una firma común `algoritmo(budget, problema, rng)`.

**Problemas.** Rastrigin y Rosenbrock en dimensión 2, 10 y 30 (dominio [-5.12, 5.12]^d), y TSP euclidiano con 20, 30 y 50 ciudades (puntos uniformes en [0, 100]², semilla 20250806).

**Protocolo.**
- **Presupuesto igual en evaluaciones**, contado con el `Budget` de la semana 11 copiado sin cambios. El tope es **10 000 × dimensión** en continuo (regla CEC: 20 000, 100 000 y 300 000) y **1 000 × ciudades** en TSP (20 000, 30 000 y 50 000). Toda candidata puntuada cuenta como una evaluación, aunque se pudiera calcular por diferencia.
- **10 semillas** (0 a 9) por configuración. Reportamos mediana con IQR, y media ± desviación en `resumen.md`.
- **Hiperparámetros fijados antes de correr:** los del studio para PSO, ABC y ACO; los elegidos a priori para GA y SA.
- **Baselines:** búsqueda aleatoria en todo; hill climbing con reinicios en continuo; vecino más cercano + 2-opt en TSP.
- **Verificación en cada corrida:** gasta todo su presupuesto, devuelve una solución válida y su valor coincide con el mejor que registró el `Budget` (258 pruebas).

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

Figuras: `fig/convergencia_*.png` (9 curvas, mediana y banda IQR, eje x = evaluaciones), `fig/escalado.png`, `fig/caja_finales.png`, `fig/hiper_ga_*.png` y `fig/llm_*.png`.

### Lo más importante: una baseline "tonta" le gana a todas las metaheurísticas en Rosenbrock

**En Rosenbrock 10 y 30, el hill climbing con reinicios es el mejor método,** con mediana 0.00104 y 0.0201. El mejor de los cinco algoritmos bioinspirados es ABC, con 0.0892 y 1.18, entre 60 y 85 veces peor. En TSP, **el vecino más cercano + 2-opt empata con el mejor algoritmo** en los tres tamaños (368.8, 473.9 y 576.2) y llega a ≤ 0.1 % del mejor tour en 26 de 30 corridas, más que cualquier metaheurística (ACO, 21 de 30). Y tarda 0.4 s por corrida; ACO, 25 s.

La **búsqueda aleatoria** quedó última en los 9 problemas: las metaheurísticas sí aprovechan la estructura, pero no siempre superan a una búsqueda local con buen paso.

## 3. Estudio de hiperparámetros (GA)

Grilla población {20, 50, 100, 200} × probabilidad de mutación {0.01, 0.05, 0.1, 0.2}, con 5 semillas, sobre Rastrigin 10 y TSP 30 (`results/hiper_ga.csv`, `results/hiper_ga_tabla.md`, `fig/hiper_ga_rastrigin10.png` y `fig/hiper_ga_tsp30.png`).

- **La mutación es el parámetro que importa.** En Rastrigin, con pmut ≤ 0.05 casi todas las celdas llegan a 0; con 0.2 la mediana sube a 13.3 (con población 200). El efecto (6.9) supera de lejos la variación entre semillas (IQR mediano 0.13). En TSP es al revés: pmut = 0.01 es lo peor (560 a 572 con población baja), porque sin la inversión OX no deshace cruces de aristas.
- **La población importa menos y depende de la mutación.** En Rastrigin, con mutación alta, más población empeora (menos generaciones para refinar). En TSP, su efecto (20.6) no supera la dispersión entre semillas (20.9): con 5 semillas no podemos decir que importe.
- El default (50, 0.05) está entre los mejores en Rastrigin, pero en TSP 30 da 498 contra 473.9 de la mejor celda: **el GA de la corrida principal probablemente está subestimado en TSP** (sección 7).

## 4. Brazo LLM (opción A, estilo FunSearch)

**Por qué A.** B solo afina un algoritmo que ya entendemos, y C no aporta suficiente contenido. A es la única opción que puede producir una heurística nueva y legible, y nos obliga a construir un evaluador seguro y a defender qué significa presupuesto igual.

**Montaje.** El LLM escribe el código de `prioridad(actual, candidata, dist, sin_visitar, inicio)`, y el tour se construye eligiendo siempre la candidata de mayor prioridad. El programa inicial es el vecino más cercano. Nuestro evaluador lo ejecuta en un proceso aparte (tiempo límite, filtro de AST) sobre 5 instancias de entrenamiento (n = 30), y construye cada tour dos veces con distinto azar global para detectar heurísticas aleatorias. Las dos mejores versiones van en el prompt de la ronda siguiente (5 llamadas por ronda). Lo comparamos con el **GA de Andretty sobre 3 pesos** de una heurística paramétrica que contiene al vecino más cercano (distancia al inicio, y distancia media y mínima a las no visitadas), y con **búsqueda aleatoria** de esos pesos.

**Qué significa "presupuesto igual".** Una llamada al LLM no es una evaluación de la función. Definimos la unidad de presupuesto como **una heurística candidata evaluada por el mismo evaluador sobre las mismas 5 instancias**: 40 por corrida en los tres brazos (en el LLM, el vecino más cercano más 39 llamadas). La defendemos porque iguala lo que cada brazo puede *aprender del evaluador*, que es lo que se compara, y una llamada fallida gasta su lugar como un candidato malo del GA. No iguala el cómputo, que reportamos aparte: **226 000 tokens y 65 min de generación** para las 390 llamadas, contra segundos de CPU del GA. 10 semillas por brazo; validamos en 10 instancias no vistas de n = 50.

| brazo (mediana de 10) | entrenamiento | validación n=50 | TSP 50 |
|---|---|---|---|
| LLM (FunSearch) | 541.9 | 683.5 | 718.0 |
| GA sobre pesos | 481.2 | 639.8 | 617.1 |
| aleatoria sobre pesos | 478.4 | 629.3 | 613.6 |
| vecino más cercano | 541.9 | 683.5 | 718.0 |

**El LLM no mejoró al vecino más cercano en 9 de 10 corridas**: su mejor programa siguió siendo el inicial. Solo 5 de los 324 programas válidos lo superaron, y todos en la semilla 7. Los brazos paramétricos mejoran 11 % en entrenamiento y 7 % en validación, y el GA no supera a la búsqueda aleatoria: con 40 evaluaciones y población 5 hace apenas 8 generaciones.

**Tasa de compilación y caídas (390 programas, ninguno descartado, `fig/llm_estados.png`):** 83.1 % válidos; 6.7 % salida inválida (casi siempre `inf` o `nan`); 6.4 % caídas al ejecutar (`max()` de lista vacía, índices fuera de rango, `math domain error`); 2.8 % no compilan; 0.5 % usan azar; 0.3 % import prohibido, y 0.3 % una llamada que Ollama rechazó con error 500 tras 4 reintentos.

**Interpretabilidad.** El mejor programa del LLM (semilla 7) devuelve, para cada candidata *c*, el mayor "desvío" max_x [d(a,x) + d(x,c) − d(a,c)] sobre las ciudades no visitadas *x*. Se lee línea por línea, pero no sabemos explicar por qué funcionaría. Además, **no generaliza**: mejora en TSP 50 (657 contra 718) y empeora en TSP 20 (449 contra 406) y TSP 30 (578 contra 526). Su comentario dice "maximum reduction", pero calcula otra cosa. En cambio, **el vector de pesos sí se explica**: el peso de la distancia media a las no visitadas es negativo en 19 de las 20 corridas paramétricas (entre −0.7 y −0.99 en 14). Es decir, conviene **visitar primero las ciudades alejadas del resto** para no dejarlas aisladas al final, el defecto conocido del vecino más cercano. Con un modelo de 3B la ventaja de interpretabilidad de FunSearch no apareció: el código es legible, pero las ideas eran malas, y un peso explicó más que el programa.

## 5. Duel Scorecard

**Clásico:** el mejor método sin LLM en cada problema. **LLM:** la heurística evolucionada por qwen2.5:3b. **Híbrido:** el LLM más nuestro evaluador, como lo usamos en la práctica.

| Eje | Clásico (mejor sin LLM) | LLM (heurística evolucionada) | Híbrido (LLM + evaluador) | Evidencia |
|---|---|---|---|---|
| Corrección | Éxito 10/10 en 4 de 6 continuos y en los 3 TSP (≤ 0.1 % del mejor tour) | Ninguna corrida supera a los pesos paramétricos | 100 % de tours válidos: el evaluador rechaza programas rotos | `resumen.md`, `llm_comparacion.csv` |
| Garantía | Ninguna; el 2-opt garantiza un óptimo local 2-opt | Ninguna | Tour válido garantizado por el evaluador; calidad, ninguna | — |
| Costo | Igual en evaluaciones (10 000·d / 1 000·n); CPU de 0.4 s (2-opt) a 25 s (ACO) por corrida | 22 600 tokens y 392 s por corrida | Lo mismo más 40 evaluaciones de heurísticas | `finales.csv`, `llm_costos.csv` |
| Latencia | Mediana 0.4–25 s; p95 hasta 73 s (ACO) | Mediana 4.2 s por llamada (10.1 s de media) | ~7 min por corrida | `resumen.md` |
| Reproducibilidad | Misma semilla, mismo resultado (pruebas); IQR reportado | Idéntico con semilla fija y caché; 9 de 10 semillas acaban en el mismo programa | Ídem | `tests/`, `.llm_cache/` |
| Escalado | ABC estable en Rastrigin; SA y GA se degradan con la dimensión | Mejora en TSP 50, empeora en TSP 20 y 30 | — | `fig/escalado.png` |
| Interpretabilidad | Pesos legibles: "visita primero las ciudades alejadas" | Código legible, lógica poco explicable | — | sección 4 |
| Modo de falla | Estancamiento en un óptimo local (Rastrigin 30 para SA, HC y PSO) | 16.9 % de programas inválidos (6 tipos) | El evaluador convierte cada falla en un estado | `fig/llm_estados.png` |

## 6. No Free Lunch: qué algoritmo sirvió para qué estructura

- **Rastrigin es multimodal pero separable**, y ahí gana **ABC**: es el único que llega a ~0 en dimensión 30. Su operador cambia **una coordenada por vez**, que en una función separable equivale a optimizar cada una aparte. Para comprobarlo, **rotamos Rastrigin** con una matriz ortogonal fija (dim 10, 100 000 evaluaciones, 10 semillas, `results/rotacion.csv`). La rotación conserva multimodalidad y óptimo, pero acopla las coordenadas. **ABC pasa de 0 a 23.6** y el GA (BLX-α y mutación por gen, también por coordenada) de 4.3e-14 a 9.45. SA, hill climbing y la búsqueda aleatoria, que se mueven igual en todas las direcciones, casi no cambian (34.6 → 35.6, 12.4 → 14.4, 57.2 → 58.2). **La ventaja de ABC venía de la separabilidad, no de las abejas.**
- **Rosenbrock es unimodal, no separable y con un valle curvo y angosto.** Sin óptimos locales que escapar, la exploración no ayuda; hace falta refinar el paso. Por eso gana el **hill climbing que reduce el paso a la mitad** al estancarse, y PSO, con inercia decreciente, en dimensión 2. GA y SA, con paso fijo relativo al dominio, quedan lejos del fondo del valle.
- **TSP es discreto y su estructura está en las aristas.** Ganan los métodos que trabajan sobre aristas: **2-opt** (cambia dos aristas) y **ACO**, cuya feromona es justamente una memoria sobre aristas, con la visibilidad 1/d (β = 2) como sesgo hacia vecinos cercanos. El GA con OX conserva el **orden** más que las aristas, y es el peor no aleatorio en TSP 50.

## 7. Dónde pudimos ser injustos

1. **Presupuesto igual en evaluaciones no es igual cómputo.** Con las mismas evaluaciones, ACO usa 25 s por corrida y NN + 2-opt 0.4 s. No se cobra el trabajo de ACO para construir cada tour, ni el uso "gratis" de la matriz de distancias en el tour inicial del vecino más cercano. Contar evaluaciones favorece a quien trabaja mucho entre evaluaciones.
2. **No ajustamos a todos por igual.** PSO, ABC y ACO usan defaults que el profesor ya ajustó para el studio; los de GA y SA los elegimos nosotros sin ajuste. SA usa un paso fijo de 0.1 × dominio, demasiado grande en dimensión 30, lo que explica en parte su mal resultado en continuo. El GA es el único con estudio de hiperparámetros, y ese estudio muestra que en TSP su default está lejos de lo mejor. No cambiamos sus defaults, para no darle un ajuste que los demás no tuvieron: su resultado en TSP es una cota pesimista.
3. **Las baselines tuvieron una oportunidad justa, quizá más.** Nuestro hill climbing reduce el paso cuando se estanca; uno de paso fijo habría quedado mucho peor en Rosenbrock. Lo decidimos antes de correr para no pelear contra un hombre de paja, pero es más que "plain hill climbing".
4. **Instancias y medidas.** Hay una sola instancia TSP por tamaño, anidadas por compartir semilla, y el "éxito" se mide contra el mejor tour visto, no contra el óptimo demostrado. Rastrigin tiene el óptimo en el centro del dominio, lo que puede favorecer a quien muestrea simétricamente.
5. **Brazo LLM:** igualamos candidatos, no cómputo, y el LLM gastó órdenes de magnitud más. A su favor: solo tuvo 40 candidatos y un modelo de 3B, cuando FunSearch usa millones de muestras con modelos grandes. El GA paramétrico corre con población 5, no con su default, para alcanzar a hacer generaciones. Y los rasgos de la heurística paramétrica los elegimos nosotros, lo que favorece a ese brazo.

## 8. ¿Las metáforas biológicas valieron la pena?

Con nuestros datos, **no como explicación**. ABC ganó en Rastrigin porque mueve una coordenada por vez, y cuando rotamos el problema perdió esa ventaja aunque las "abejas" siguieran siendo las mismas. ACO empató con lo mejor en TSP porque su memoria es una matriz sobre aristas, que coincide con la estructura del TSP. Pero un vecino más cercano + 2-opt, que no imita a ningún animal, llegó al mismo tour unas cien veces más rápido en TSP 50. Hormigas y abejas ni siquiera compiten en el mismo problema (ACO es discreto, ABC continuo); lo que las distingue es **cómo guardan la memoria**: ACO, en feromona compartida sobre aristas que se evapora; ABC, en fuentes con contadores de intentos y reinicios. Esa memoria y el operador de movimiento predicen dónde gana cada uno; la metáfora no predijo nada que no dijeran ya la separabilidad, la multimodalidad y la discreción del problema. Las metáforas sirvieron para inventar y recordar los algoritmos, no para explicar los resultados.
