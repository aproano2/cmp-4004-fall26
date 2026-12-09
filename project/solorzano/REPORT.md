# Capstone Project - Rutas cortas en mapas

**Integrantes** · Estefania Solorzano, Daniela Urbina y Sol Segovia

## 1. Problema y motivación

Buscamos la ruta más corta entre dos casillas de un mapa con obstáculos. Los movimientos permitidos son arriba, abajo, izquierda y derecha. Cada movimiento cuesta 1.

Comparamos tres métodos sobre los mismos mapas: A*, un modelo de lenguaje local y un híbrido que usa al modelo para sugerir una ruta. Queríamos ver si esa sugerencia ayudaba a A* a explorar menos nodos y si el ahorro compensaba el tiempo de consultar al modelo.

Para evaluar cada resultado hicimos dos comprobaciones. Primero revisamos si la ruta se puede recorrer desde el inicio hasta la meta. Si es válida, comparamos su costo con el mínimo calculado mediante BFS.

## 2. Enfoque clásico

Implementamos A* con distancia Manhattan. A* prioriza cada nodo usando `g + h`, donde `g` es el costo de lo que ya recorrió y `h` estima cuánto falta para llegar a la meta. Para calcular `h`, sumamos la diferencia de filas y la diferencia de columnas entre la casilla actual y la meta.

Con los movimientos de nuestro problema, Manhattan es un límite inferior del costo restante. Para llegar a la meta hay que cubrir al menos esas diferencias de fila y columna. Los obstáculos pueden obligar a dar un rodeo. Por eso A* con esta heurística encuentra una ruta óptima cuando existe.

El verificador comprueba que la ruta empiece y termine en las casillas correctas, avance entre vecinos permitidos y evite los muros. En los **120 mapas**, todas las rutas de A* pasaron esa revisión y tuvieron el mismo costo mínimo que BFS.

## 3. Enfoque LLM

Usamos `qwen2.5:3b` con Ollama y el módulo `aicourse`, que guarda las respuestas en `.llm_cache/`. La inferencia se ejecutó en la GPU de la laptop, como vimos en `ollama ps`. Cada prompt incluye el mapa como texto, las coordenadas de inicio y meta y las reglas de movimiento. En el mapa, `S` marca el inicio, `G` la meta, `#` un muro y `.` una casilla libre.

Pedimos una lista JSON de coordenadas `[fila, columna]` con índices desde 0. Si la respuesta trae varias listas, el parser toma la última lista de pares de enteros y la pasa al verificador. Una salida sin lista se clasifica como formato inválido. Una ruta con un salto o un muro se registra como fallo tal como salió del modelo.

### Prompts probados

Usamos 8 mapas piloto, 2 por tamaño, generados con la semilla 99. Ese conjunto sirvió para elegir el prompt antes de correr la evaluación principal. Las cuatro versiones se probaron con temperatura 0.5 y semilla del modelo 1.

| Versión | Qué cambia | Rutas válidas [IC 95%] | Tiempo medio en s [IC 95%] |
|---|---|---|---|
| v1 | Mapa sin números de fila ni columna | 0/8 [0% a 32,4%] | 1,50 [1,25 a 1,75] |
| v2 | Mapa con índices y lista explícita de muros | 0/8 [0% a 32,4%] | 1,33 [1,31 a 1,35] |
| v3 | v2 con un ejemplo resuelto de 5x5 | 1/8 [2,2% a 47,1%] | 1,49 [1,36 a 1,62] |
| v4 | v2 con razonamiento paso a paso antes de `RUTA:` | 0/8 [0% a 32,4%] | 7,97 [6,65 a 9,29] |

Para las proporciones usamos intervalos de Wilson al 95%. Para el tiempo medio usamos 10.000 remuestreos bootstrap estratificados por tamaño de mapa, con la semilla 2026.

Elegimos **v3** porque fue la única versión que produjo una ruta válida en el piloto. Con ocho mapas por versión y los intervalos de la tabla, la diferencia sirve para escoger el prompt, pero queda incertidumbre sobre cuál rendiría mejor en otro conjunto. La v4 tardó unas cinco veces lo que tardó la v3 y devolvió cero rutas válidas.

### Corrida final

Fijamos el prompt v3 y consultamos cada mapa con las semillas del modelo **1, 2 y 3**, a temperatura **0.5**. En total fueron **360 corridas**. El tiempo de una consulta exitosa viene de `total_duration` de Ollama y se guarda en la caché. La extracción y la validación de la ruta se hacen después de esa medición. Los resultados del informe salen del archivo original `results/llm.csv`, que también conserva el tiempo del caso que terminó en timeout.

## 4. Arquitectura híbrida

El LLM propone una ruta, el verificador revisa si es válida y A* produce o confirma la solución.

```mermaid
flowchart TD
    A[Mapa] --> B[Propuesta del LLM]
    B --> C{Ruta válida}
    C -->|Sí| D["A* con cota U"]
    C -->|Inválida o sin respuesta| E["A* normal"]
    D --> F{Existe una ruta de menor costo}
    F -->|Sí| G[Usar la ruta de A*]
    F -->|No| H[Usar la ruta verificada del LLM]
    E --> G
    G --> I[Ruta óptima]
    H --> I
```

Si el verificador acepta la propuesta, su costo `U` es una cota superior porque ya tenemos una ruta que se puede recorrer. A* puede descartar los nodos cuyo `g + h` sea mayor o igual que `U`: incluso con la estimación más favorable, esos nodos no pueden llevar a una ruta más corta. Si A* encuentra una mejora, devuelve esa ruta. Si termina la búsqueda sin encontrarla, la propuesta ya es óptima. Cuando el LLM devuelve una ruta inválida o no responde, usamos A* normal.

Para la **ablación**, ejecutamos el mismo código sobre los mismos mapas y propuestas con `usar_cota=False`. Esto nos permite medir cuánto cambia la búsqueda por usar la cota. La versión sin cota expandió exactamente los mismos nodos que A* clásico en los casos correspondientes. `code/test_hibrido.py` también prueba este comportamiento, el respaldo con A* y el caso de una propuesta válida que se puede mejorar.

## 5. Diseño experimental

Generamos **120 mapas con solución**, repartidos en cuatro tamaños: **5x5, 7x7, 9x9 y 11x11**. Para cada tamaño generamos 10 mapas con cada una de las semillas **11, 22 y 33**. Fijamos el inicio y la meta en esquinas opuestas y pusimos muros en cerca del 25% de las casillas disponibles.

A* se ejecutó una vez por mapa. Para el LLM y el híbrido usamos las tres semillas del modelo por mapa. El híbrido y la ablación partieron de las mismas 360 propuestas del LLM. Guardamos el costo mínimo de referencia calculado por BFS para cada mapa.

Medimos validez, optimalidad y tiempo. En A*, el híbrido y la ablación también registramos los nodos expandidos. Para A* usamos `perf_counter` alrededor de la búsqueda. Para el híbrido sumamos el tiempo de consulta registrado en `llm.csv` al tiempo local de verificar la propuesta y ejecutar A*.

En la comparación principal mostramos las medianas con P25 y P75 para tiempos y expansiones. Los intervalos de Wilson por corrida permiten comparar las proporciones con el mismo formato. La dependencia entre las tres semillas de un mapa se discute en la sección 8.

## 6. Resultados

### Duel Scorecard

| Métrica | A* clásico | LLM solo | Híbrido |
|---|---|---|---|
| Rutas válidas [IC Wilson 95%] | 120/120 · 100% [96,9% a 100%] | 2/360 · 0,6% [0,2% a 2,0%] | 360/360 · 100% [98,9% a 100%] |
| Rutas óptimas [IC Wilson 95%] | 120/120 · 100% [96,9% a 100%] | 2/360 · 0,6% [0,2% a 2,0%] | 360/360 · 100% [98,9% a 100%] |
| Tiempo total en ms, mediana [P25 a P75] | 0,041 [0,026 a 0,060] | 1269 [1046 a 1594] | 1269 [1046 a 1594] |
| Nodos expandidos, mediana [P25 a P75] | 34 [19 a 51] | — | 34 [19 a 51] |
| Pasos de más en las rutas válidas | 0 en las 120 | 0 en las 2 | 0 en las 360 |
| Garantía de optimalidad | Sí, con Manhattan en estos mapas | Sin garantía | Sí, con A* y una cota verificada |

Los datos por corrida están en `results/classical.csv`, `results/llm.csv`, `results/hybrid.csv` y `results/ablation.csv`. El resumen generado está en [results/scorecard.md](results/scorecard.md).

### Optimalidad por tamaño

![Rutas óptimas de A* por tamaño](fig/optimalidad_clasico.png)

![Rutas válidas y óptimas del LLM por tamaño](fig/llm_validas_por_tamano.png)

A* devolvió rutas óptimas en los cuatro tamaños. El LLM acertó en `5x5_s11_10` con la semilla 1 y en `7x7_s22_03` con la semilla 2. El híbrido aprovechó esas dos propuestas y usó A* como respaldo en las otras **358 corridas**.

### Tiempo total

![Tiempo total por tamaño](fig/tiempo_total_por_tamano.png)

La mediana del híbrido fue de **1,27 s** por corrida, frente a **0,041 ms** de A*. Dentro del híbrido, verificar y buscar tomó en mediana **0,06 ms**. Casi toda la espera vino de la consulta al modelo. El caso más lento fue `9x9_s11_06`, semilla 1, que tardó unos **302 s** en devolver el timeout. El híbrido esperó ese tiempo antes de pasar a A*.

### Nodos con y sin cota

![Nodos expandidos con y sin cota](fig/nodos_con_sin_cota.png)

El híbrido expandió **13.636 nodos** y la ablación **13.680**. La cota ahorró **44 expansiones**, cerca del **0,32%** del total. El ahorro se concentra en las dos propuestas válidas del LLM: en esos casos se pasó de 17 y 27 expansiones a cero.

Las barras grises muestran una referencia usando la ruta óptima de A* como propuesta. En 116 de los 120 mapas, el costo óptimo coincide con Manhattan y se puede confirmar la cota sin expandir nodos. En esa referencia se expandirían 131 nodos por cada recorrido de los 120 mapas, frente a 4.560 sin cota. La figura muestra cuánto podría reducirse la búsqueda con propuestas muy buenas. En la corrida real, el LLM aportó una cota válida en dos ocasiones.

## 7. Análisis de fallos

Asignamos cada corrida del LLM a una categoría según el resultado del parser, el verificador o la comparación con BFS.

![Fallos del LLM por tamaño y categoría](fig/llm_fallos_por_categoria.png)

| Categoría | Corridas | % de corridas | IC 95% | ¿Se detecta sin BFS? | Ejemplo o detalle |
|---|---:|---:|---|---|---|
| Óptima | 2 | 0,6% | 0,0% a 1,4% | La validez sí, el costo óptimo requiere certificación | `5x5_s11_10`, semilla 1 |
| Válida pero más larga | 0 | 0,0% | — | Requiere comparar con un óptimo | Sin casos observados |
| Formato inválido | 0 | 0,0% | — | Sí | Sin casos observados |
| Choca con muro | 339 | 94,2% | 90,8% a 96,9% | Sí | En `5x5_s11_02`, semilla 1, la ruta pasa por `[1,1]`, que es un muro |
| Salto o diagonal | 18 | 5,0% | 2,5% a 7,8% | Sí | En `5x5_s11_01`, semilla 1, la ruta salta de `[0,2]` a `[2,2]` |
| Inicio incorrecto o meta no alcanzada | 0 | 0,0% | — | Sí | Sin casos observados |
| Error del backend | 1 | 0,3% | 0,0% a 0,8% | Sí | `9x9_s11_06`, semilla 1, terminó en timeout |

Para las categorías observadas estimamos los intervalos al 95% con 10.000 remuestreos bootstrap y la semilla 2026. Remuestreamos mapas dentro de cada tamaño y mantuvimos juntas sus tres corridas. El guion indica que la categoría tuvo cero casos observados.

El fallo más frecuente fue atravesar muros. Vimos incluso la misma secuencia de coordenadas en dos mapas de 5x5: fue óptima en `5x5_s11_10` y atravesó un muro en `5x5_s11_02`. Ese ejemplo explica por qué revisamos cada propuesta contra el mapa correspondiente.

Una ruta válida pero más larga puede pasar el verificador, por lo que sería un fallo silencioso si solo revisáramos los movimientos. En este experimento, las dos rutas válidas del LLM también fueron óptimas. La muestra de rutas válidas es pequeña para estimar la frecuencia de ese fallo. En el híbrido, una ruta válida más larga serviría como cota y A* buscaría una mejora. Hay una prueba en `code/test_hibrido.py` que comprueba ese caso.

Durante la evaluación hubo tres timeouts iniciales. Dos consultas respondieron al reintentarlas y una volvió a dar timeout. Ese último caso quedó registrado en `results/llm.csv`. Las respuestas disponibles están en `.llm_cache/` y las rutas extraídas se guardan en la columna `route`.

## 8. Dónde pudo ser injusta la comparación

- **Modelo y prompt.** Probamos un solo modelo local de 3B parámetros. Elegimos el prompt con ocho mapas piloto y usamos temperatura 0.5 en toda la evaluación. Otro modelo, otra representación del mapa o una temperatura distinta podrían cambiar los resultados.
- **Tres corridas por mapa.** Las semillas del LLM usan los mismos 120 mapas, de modo que las 360 observaciones pueden estar relacionadas. Los intervalos de Wilson por corrida podrían ser más estrechos de lo que corresponde. Por semilla, el LLM encontró **1/120, 1/120 y 0/120 rutas óptimas** con las semillas 1, 2 y 3, respectivamente.
- **Equipos y medición.** A* se midió en la computadora de la parte clásica. Ollama usó GPU en la laptop de la parte del LLM y el procesamiento local del híbrido se midió en un tercer equipo. Tomamos los tiempos como una comparación de orden de magnitud. Para comparar diferencias pequeñas convendría correr todo en la misma máquina de principio a fin.
- **Tamaño de los mapas.** El mapa más grande es de 11x11 y A* terminó rápido en todos los casos. Para saber cuándo una buena cota empieza a compensar el costo de consultar al modelo, harían falta mapas más grandes o restricciones que compliquen la búsqueda.

## 9. Recomendación de despliegue

Para estos mapas **desplegaríamos A***. Encontró la ruta óptima en los 120 casos y su mediana fue de 0,041 ms. El híbrido mantuvo la calidad con el respaldo clásico, pero solo dos propuestas sirvieron como cota y la mediana total subió a 1,27 s.

En el sistema desplegado registraríamos la validez de las rutas, los casos sin solución y el percentil 95 de la latencia. Si volvemos a probar el híbrido, registraríamos también cuántas propuestas pasan el verificador, cuánto trabajo ahorra cada cota y cuántas veces se activa el respaldo. Pondríamos un límite de espera antes de pasar a A* para evitar que una consulta como la de 302 s bloquee al usuario.

Revisaríamos la decisión si en mapas más grandes el LLM pudiera proponer rutas válidas con frecuencia y el tiempo que ahorra en la búsqueda superara el tiempo de la consulta.

## 10. Qué haríamos con tres meses más

1. **Probar mapas más grandes.** Pasar de 25x25 a 200x200 y medir en qué tamaños una buena cota empieza a ahorrar tiempo.
2. **Pedir puntos intermedios.** Probar si el LLM puede sugerir unas pocas casillas útiles y usar A* para unirlas. La ruta completa se verificaría antes de usarla como cota.
3. **Reparar tramos de una propuesta.** Conservar las partes válidas y reconstruir con A* los segmentos que chocan con muros. Medir cuánto cuesta esa reparación y cuánto aporta a la búsqueda.
4. **Comparar modelos y condiciones.** Correr los tres métodos en el mismo equipo, repetir las mediciones de tiempo y probar otros modelos, prompts y temperaturas con un límite de espera definido.

Los comandos para regenerar las tablas y las figuras están en [README.md](README.md).
