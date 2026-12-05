# Homework 3 — Optimization

**Integrantes** · Daniela Urbina, Estefanía Solórzano y Sol Segovia

## Duel Scorecard

| Prueba | Metaheurísticas | Baselines y referencia | Resultado |
|---|---|---|---|
| Rastrigin | PSO, SA | Random Search y Hill Climbing con reinicios | PSO en 2D, 10D y 30D |
| Rosenbrock | PSO, SA | Random Search y Hill Climbing con reinicios | PSO en 2D y SA en 10D y 30D por mediana |
| TSP | ACO, SA | Rutas aleatorias y vecino más cercano + 2-opt | Empate de ACO, SA y NN + 2-opt en 20. NN + 2-opt en 30. ACO en 50 |
| Ajuste de PSO | Qwen2.5 3B | Grilla y búsqueda aleatoria | Mejor validación · Grilla, Aleatorio |

El benchmark principal suma **240 corridas continuas y 120 de TSP**, más 30 de ablación. Cada configuración se probó con las mismas 10 semillas (20250806–20250815) y **10.000 evaluaciones por corrida**. Usamos `Budget` del Studio 11 para contar las llamadas y guardar el mejor costo acumulado. Se minimiza en los dos dominios. Ninguno de los métodos del benchmark principal garantiza el óptimo.

## Optimización continua

PSO parte del Studio 11. El recocido simulado, SA, se implementó desde cero en `code/sa.py` con aceptación de Metropolis y enfriamiento geométrico. En continuo, los cuatro métodos usaron el dominio [-5.12, 5.12] en cada coordenada. Una evaluación cuesta una llamada a la función objetivo, incluidas las pruebas para calibrar la temperatura y los reinicios. Resultados como **mediana [P25, P75]**.

| Función | Dim. | PSO | SA | Random Search | Hill Climbing |
|---|---:|---:|---:|---:|---:|
| Rastrigin | 2 | **0 [0, 0]** | 0.99497 [0.96184, 1.1551] | 0.59103 [0.24956, 0.68204] | 0.0023752 [0.0014464, 0.0042314] |
| Rastrigin | 10 | **7.9597 [7.2135, 11.193]** | 57.712 [41.545, 72.771] | 71.482 [70.451, 72.873] | 14.696 [13.795, 17.509] |
| Rastrigin | 30 | **63.345 [54.21, 74.62]** | 205.98 [180.36, 237.33] | 338.88 [324.72, 349.87] | 116.35 [95.447, 139.25] |
| Rosenbrock | 2 | **7.5722e-15 [1.383e-16, 5.2436e-14]** | 2.0756e-05 [2.3507e-06, 3.3801e-05] | 0.018065 [0.0076443, 0.050446] | 0.0054722 [0.002931, 0.007031] |
| Rosenbrock | 10 | 4.3087 [1.4456, 5.0919] | **3.5738 [2.727, 4.5133]** | 3234 [3050.5, 3658.5] | 7.7771 [6.4924, 8.6801] |
| Rosenbrock | 30 | 82.281 [75.52, 92.739] | **28.339 [26.173, 64.91]** | 97465 [87825, 1.0885e+05] | 117.22 [104.74, 176.79] |

**Random Search sí fue competitivo frente a SA en Rastrigin 2D.** Su mediana fue 0.591 frente a 0.995. En Rastrigin 10D también se solaparon sus bandas finales. En Rosenbrock 10D, SA tuvo menor mediana que PSO (3.57 frente a 4.31) con intervalos que se solapan. La diferencia de medianas fue mayor en 30D (28.34 frente a 82.28).

La línea de cada panel es la mediana del mejor costo acumulado. La banda cubre P25 a P75 de las 10 semillas y el eje x cuenta evaluaciones.

![Convergencia en Rastrigin](fig/rastrigin_convergence.png)

![Convergencia en Rosenbrock](fig/rosenbrock_convergence.png)

## TSP

Una instancia euclidiana fija por tamaño, generada con `make_tsp` y semilla 20250806. Una evaluación equivale a puntuar una ruta cerrada completa mediante `Budget`. ACO adapta el código del Studio a cada matriz de distancias. SA usa movimientos 2-opt y empieza con una permutación aleatoria. El baseline NN + 2-opt empieza con vecino más cercano, acepta mejoras al recorrer el vecindario y reinicia cuando se estanca. También medimos ACO con α = 0 como ablación.

| Ciudades | ACO | SA | NN + 2-opt | Rutas aleatorias | ACO sin feromona |
|---:|---:|---:|---:|---:|---:|
| 20 | **368.82 [368.82, 368.82]** | **368.82 [368.82, 372.75]** | **368.82 [368.82, 368.82]** | 669.14 [662.81, 691.41] | 405.94 [397.05, 413.32] |
| 30 | 477.08 [476.12, 477.84] | 482.97 [477.44, 490.07] | **474.87 [473.96, 478.94]** | 1082.1 [1072, 1095.3] | 564.76 [547.1, 577.02] |
| 50 | **576.17 [576.17, 576.17]** | 604.03 [588, 609.9] | 583.69 [579.5, 588.88] | 1999.8 [1979, 2017.3] | 890.9 [871.49, 914.07] |

NN + 2-opt empató la mejor mediana en 20 ciudades y obtuvo la menor en 30. En 50 ciudades, su mediana fue 583.69, un 1.3 % mayor que la de ACO (576.17). Ambos métodos alcanzaron una longitud de 576.17 en al menos una corrida.

![Convergencia en TSP](fig/tsp_convergence.png)

## Estudio de hiperparámetros de PSO

Grilla 5 × 5 de tamaño del enjambre n y atracción c = c1 = c2 en Rastrigin 10D. Usamos cinco semillas (20250906–20250910) y 10.000 evaluaciones por corrida. Las celdas muestran la mediana.

| n / c | 0.5 | 1.0 | 1.5 | 2.0 | 2.5 |
|---:|---:|---:|---:|---:|---:|
| 10 | 22.91 | 11.94 | 10.94 | 5.97 | 19.32 |
| 20 | 22.88 | 11.94 | 5.97 | **4.97** | 15.59 |
| 30 | 11.94 | 13.93 | 5.97 | 6.13 | 22.33 |
| 50 | 19.90 | 11.94 | 4.98 | 12.07 | 25.08 |
| 80 | 9.95 | 10.94 | 6.00 | 7.73 | 26.67 |

El mejor punto fue n = 20, c = 2.0 con mediana 4.975. Un resumen descriptivo de la variación de las 25 medianas atribuye 74.4 % a c, 2.9 % a n y 22.7 % a su interacción. c = 2.5 rindió peor que c = 1.5 en cada fila. El efecto de n por sí solo fue pequeño y cambió con c.

![Heatmap de hiperparámetros de PSO](fig/pso_heatmap.png)

## Opción B · LLM como ajustador

Elegimos esta opción porque la convergencia de PSO da una señal que el modelo puede usar para escoger el siguiente ajuste. El espacio son los 25 pares del heatmap. Los tres ajustadores arrancaron con n = 30, c = 1.5. Cada uno evaluó **9 configuraciones distintas**, con las mismas cinco semillas y presupuesto por configuración. La grilla recorrió un subconjunto fijo 3 × 3. El aleatorio muestreó sin reemplazo del catálogo. Qwen recibió las medianas por configuración en las evaluaciones 100, 1.000, 3.000, 6.000 y 10.000. La salida estructurada limitó el identificador a los candidatos todavía disponibles. La mejor configuración de cada brazo volvió a evaluarse con 10 semillas reservadas (20251006–20251015).

| Estrategia | n, c elegidos | Mediana de ajuste | Validación [P25, P75] | Tokens entrada/salida | LLM (s) | PSO en ajuste (s) |
|---|---:|---:|---:|---:|---:|---:|
| Grilla | 30, 1.5 | 5.970 | 5.472 [4.229, 5.970] | 0/0 | 0.00 | 4.81 |
| Aleatorio | 30, 1.5 | 5.970 | 5.472 [4.229, 5.970] | 0/0 | 0.00 | 6.69 |
| Qwen2.5 3B | 50, 1.5 | 4.977 | 6.468 [5.970, 9.452] | 4531/248 | 50.77 | 2.22 |

En ajuste, la mediana más baja fue 4.977 (Qwen2.5 3B). En las diez semillas nuevas fue 5.472 (Grilla, Aleatorio). Qwen escogió n = 50 y c = 1.5. En CPU, la carga inicial de Qwen tomó 2.00 s adicionales. El tiempo de PSO suma el tiempo de sus corridas medido con reloj de pared. La inferencia se informa aparte. Las repeticiones por caché conservan los tiempos de las consultas originales.

En el piloto de la Persona 3, el modelo repitió 4 de 8 propuestas. En una segunda prueba con el catálogo y salida libre, 6 de 8 consultas necesitaron respaldo aleatorio. En el experimento principal, 8 de 8 propuestas fueron aceptadas directamente. Los CSV de los pilotos y las respuestas del modelo se conservan como evidencia.

**Interpretabilidad.** Qwen propuso `n = 50, c = 1.5` y se confundió con el costo que usó para justificarlo. El 71.68 era la mediana a las 100 evaluaciones de otra configuración (`n = 30, c = 2.0`). Frente a la configuración elegida por la grilla y la búsqueda aleatoria, Qwen mantuvo `c = 1.5` y aumentó el número de partículas de 30 a 50. Con el mismo presupuesto, eso permite evaluar más candidatos por ronda y hacer menos rondas. Su propuesta obtuvo una mediana de 4.977 durante el ajuste y de 6.468 en la validación. Con las semillas nuevas, la grilla y la búsqueda aleatoria obtuvieron una mediana menor de 5.472.

![Comparación de ajustadores](fig/tuner_comparison.png)

## No Free Lunch

- **Rastrigin** es separable y tiene muchos mínimos locales. Las partículas permiten mantener varias posiciones y buscar en distintas cuencas. PSO obtuvo la mejor mediana en las tres dimensiones de este benchmark.
- **Rosenbrock** tiene coordenadas acopladas y un valle estrecho y curvo. SA mueve varias coordenadas a la vez y puede aceptar un paso que aumenta el costo. Esa combinación es compatible con el avance por el valle y coincide con sus menores medianas en 10D y 30D. El Hill Climbing usado aquí modifica una coordenada por propuesta.
- En **TSP** se buscan permutaciones y el costo se construye con aristas. NN + 2-opt aprovecha distancias y cambios locales desde su primera ruta. ACO aprende qué aristas aparecen en rutas cortas y logró la menor mediana en 50 ciudades. Una instancia por tamaño limita lo que podemos generalizar.

## Where we may have been unfair

- **Presupuesto.** Igualamos evaluaciones completas, que es la unidad que cuenta `Budget`. Construir un tour con ACO consulta distancias durante el recorrido. Un 2-opt optimizado podría puntuar un vecino mediante la diferencia de dos aristas y tardar menos que calcular la ruta completa. El resultado podría cambiar al igualar tiempo de reloj.
- **Ajuste.** El PSO principal y ACO usaron los valores del Studio. SA recibió una calibración preliminar en otras semillas. El Hill Climbing tuvo paso del 5 % del rango y reinicio tras 30 intentos sin mejora. La grilla de PSO se reporta aparte para evitar trasladar la mejor combinación de ajuste al benchmark principal.
- **Baselines.** Todos agotaron el presupuesto. NN + 2-opt pudo reiniciar desde distintas ciudades y el generador aleatorio pudo seguir muestreando. En continuo, Random Search tuvo una configuración donde ganó a SA.
- **Ajustadores.** Igualamos 9 configuraciones, 5 semillas por configuración y 10.000 evaluaciones por corrida. Qwen tuvo acceso a las curvas y añadió costo de inferencia. Una corrida por estrategia deja resultados sensibles al muestreo de 9 entre 25. Los controles reservados miden nuevas semillas en Rastrigin 10D.

## ¿Se ganaron su lugar las metáforas biológicas?

La ablación de TSP 50 ayuda a ubicar el aporte. La mediana de ACO pasó de 576.17 con feromona a 890.90 al ignorarla. La cantidad mediana de aristas distintas por iteración cayó de 457 a 154.5 con feromona y terminó en 452 sin ella. El depósito proporcional a la calidad y la evaporación convierten la matriz de aristas en una memoria útil. PSO usa memoria de posiciones y funciona en un espacio con coordenadas. La metáfora da un nombre al mecanismo. Los datos respaldan el efecto del mecanismo de memoria en estas pruebas. Una comparación con ABC queda fuera de este experimento.
