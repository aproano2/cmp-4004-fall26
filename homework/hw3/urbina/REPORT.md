# Homework 3 — Optimization

**Integrantes:** Daniela Urbina, Estefanía Solórzano, Sol Segovia

## Duel Scorecard

| Eje | Metaheurísticos (PSO, SA, ACO) | Clásicos y baselines (RS, HC, NN + 2-opt, backtracking) | LLM (`qwen2.5:3b`, opción C) |
|---|---|---|---|
| Correctitud | PSO mejor mediana en 5/6 continuos; SA en 1/6; ACO mejor en TSP 50 | NN + 2-opt mejor en TSP 30; backtracking óptimo 30/30 | Óptimo 1/30, válido 8/30 |
| Garantía | Ninguna | Solo el backtracking (exacto) | Ninguna; necesita verificador |
| Costo | 6.000 / 10.000 evaluaciones | Mismo presupuesto | 37.817 tokens de entrada y 1.021 de salida (v1) |
| Latencia | ACO ~7 s por corrida en TSP 50; SA ~0.2 s | NN + 2-opt ~0.1 s; backtracking < 1 ms | 8–20 s por pedido |
| Reproducibilidad | Semillas fijas | Semillas fijas | Temperatura 0 y `.llm_cache/` |
| Escalado | PSO en Rastrigin: 0 → 58 de 2D a 30D | Rutas aleatorias: gap 81 % → 247 % | Puntaje 0.67 → 0.35 del óptimo |
| Interpretabilidad | Feromona legible como frecuencias de aristas | Totalmente legible | JSON sin razonamiento verificable |
| Modo de falla | SA atrapado en mínimos locales | 2-opt se estanca en un óptimo local | Aritmética del presupuesto; copia el ejemplo del prompt |

## Optimización continua

Probamos PSO, recocido simulado (SA, escrito desde cero en `code/sa.py`), Random Search y Hill Climbing con reinicios en Rastrigin y Rosenbrock para 2, 10 y 30 dimensiones. Cada método tuvo **6.000 evaluaciones** de la función objetivo por corrida, con límites de -5.12 a 5.12 en cada coordenada, y las mismas 10 semillas (20250806 a 20250815). `Budget` registró el mejor costo después de cada evaluación.

### Resultados

Costo final como mediana [P25, P75]; menor es mejor.

| Función | Dim. | PSO | SA | Random Search | Hill Climbing |
|---|---:|---:|---:|---:|---:|
| Rastrigin | 2 | **0 [0, 0]** | 0.890 [0.347, 1.181] | 0.671 [0.561, 0.752] | 0.00697 [0.00350, 0.01437] |
| Rastrigin | 10 | **7.960 [6.219, 7.961]** | 56.72 [47.52, 70.97] | 73.674 [71.647, 77.601] | 18.244 [15.151, 22.719] |
| Rastrigin | 30 | **58.271 [54.357, 71.246]** | 243.3 [221.2, 295.0] | 340.880 [338.450, 349.870] | 119.250 [96.928, 140.410] |
| Rosenbrock | 2 | **1.79e-10 [2.23e-11, 3.76e-09]** | 7.8e-06 [3.9e-06, 1.7e-05] | 0.02767 [0.01387, 0.11102] | 0.00616 [0.00544, 0.02699] |
| Rosenbrock | 10 | **5.412 [4.582, 6.119]** | 6.826 [5.357, 8.199] | 4103.8 [3563.5, 4760.1] | 10.230 [8.792, 12.025] |
| Rosenbrock | 30 | 92.276 [70.293, 145.700] | **53.24 [29.94, 84.90]** | 109990 [96589, 115120] | 178.230 [109.970, 204.180] |

PSO tuvo la mejor mediana en cinco de las seis configuraciones; en Rosenbrock 30D la mejor fue SA (53.2 contra 92.3). En Rastrigin, SA quedó detrás de PSO y de Hill Climbing en todas las dimensiones, y **en 2D fue peor que Random Search** (0.890 contra 0.671), porque en solo dos dimensiones el muestreo uniforme cubre bien el espacio.

### Convergencia

La línea es la mediana del mejor costo acumulado y la banda va de P25 a P75 entre las diez semillas.

![Convergencia en Rastrigin](fig/rastrigin_convergence.png)

![Convergencia en Rosenbrock](fig/rosenbrock_convergence.png)

## TSP

### Configuración

Instancias euclidianas de 20, 30 y 50 ciudades generadas con `make_tsp` del Studio (puntos uniformes en 100×100, semilla 20250806), una instancia fija por tamaño. Cada método tuvo **10.000 evaluaciones**, donde **una evaluación = una ruta completa evaluada por `Budget`**; ningún método calcula longitudes fuera del `Budget`. Mismas 10 semillas.

- **ACO:** el del Studio 11, adaptado para recibir la matriz de distancias. Parámetros del Studio sin ajustar: 20 hormigas, α=1, β=2, ρ=0.1.
- **SA:** desde una ruta aleatoria, movimiento 2-opt y enfriamiento geométrico.
- **Rutas aleatorias:** permutaciones uniformes.
- **Vecino más cercano + 2-opt:** 2-opt de primera mejora; al llegar a un óptimo local reinicia desde otra ciudad inicial, para usar todo el presupuesto.
- **Ablación:** ACO con α=0, sin feromona.

### Resultados

Longitud final, mediana [P25, P75]. *Gap* = distancia a la mejor ruta encontrada por cualquier corrida (368.8, 473.9 y 576.2), no a un óptimo demostrado.

| Ciudades | ACO | SA | NN + 2-opt | Rutas aleatorias | *ACO α=0* |
|---:|---:|---:|---:|---:|---:|
| 20 | **368.8 [368.8, 368.8]** | **368.8 [368.8, 372.8]** | **368.8 [368.8, 368.8]** | 669.1 [662.8, 691.4] | *405.9* |
| 30 | 477.1 [476.1, 477.8] | 483.0 [477.4, 490.1] | **474.9 [474.0, 478.9]** | 1082.1 [1072.0, 1095.3] | *564.8* |
| 50 | **576.2 [576.2, 576.2]** | 604.0 [588.0, 609.9] | 583.7 [579.5, 588.9] | 1999.8 [1979.0, 2017.3] | *890.9* |
| gap 50 | 0.0 % | 4.8 % | 1.3 % | 247 % | *54.6 %* |

![Convergencia en TSP](fig/tsp_convergence.png)

**La baseline específica del problema es la noticia principal.** Vecino más cercano + 2-opt empata con ACO en 20 ciudades, tiene mejor mediana en 30 (474.9 contra 477.1) y queda a 1.3 % en 50. ACO solo la supera claramente en 50 ciudades (9 de 10 semillas). SA llega al mismo valor en 20 ciudades, pero en 30 y 50 queda detrás de NN + 2-opt en 8 y 9 de 10 semillas. Las rutas aleatorias no compiten (gap de 81 % a 247 %).

## Estudio de hiperparámetros de PSO

Grilla de 5 × 5 sobre el número de partículas `n` ∈ {10, 20, 30, 50, 80} y los coeficientes `c1 = c2` ∈ {0.5, 1.0, 1.5, 2.0, 2.5}, en Rastrigin 10D con 6.000 evaluaciones y 5 semillas por combinación (`code/hyper_pso.py`, `results/pso_hyper_runs.csv`). Costo final, mediana:

| n \ c1=c2 | 0.5 | 1.0 | 1.5 | 2.0 | 2.5 |
|---|---:|---:|---:|---:|---:|
| 10 | 24.9 | 13.0 | 9.0 | 9.0 | 27.9 |
| 20 | 25.9 | 17.9 | 9.0 | 6.2 | 27.0 |
| 30 | 24.9 | 10.9 | 8.0 | **5.0** | 25.5 |
| 50 | 15.9 | 13.0 | 9.9 | 9.5 | 32.1 |
| 80 | 13.9 | 10.9 | 17.0 | 23.7 | 35.1 |

![Heatmap de hiperparámetros de PSO](fig/pso_heatmap.png)

**El parámetro que importó fue `c`.** Explica el 73 % de la variación entre las medianas de la grilla; `n` solo, el 4 %, y la interacción, el 23 %. Con `c` = 2.5 PSO falla con cualquier `n` (25–35), y con `c` = 0.5 también (14–26). `n` importa solo combinado con `c`: con 80 partículas hay pocas iteraciones, y un `c` alto ya no alcanza a converger. La configuración del Studio (n = 30, c = 1.5) da 8.0; la mejor de la grilla (n = 30, c = 2.0) da 5.0.

## Parte 3 — LLM como ajustador de hiperparámetros (opción B)

**Por qué la opción B.** Reutiliza el espacio del estudio anterior, así que sabemos dónde están las buenas configuraciones y podemos juzgar si el LLM se acerca a ellas.

**Configuración.** Ajustamos `n` ∈ [10, 80] y `c` ∈ [0.5, 2.5] en Rastrigin 10D (`code/llm_tuner.py`). **Presupuesto igual = 9 configuraciones por método**; cada configuración se mide con 5 corridas de PSO de 6.000 evaluaciones (semillas 20250806–20250810). Los tokens del LLM se reportan aparte, porque no son evaluaciones.

- **Grid search:** 3 × 3, n ∈ {10, 30, 80}, c ∈ {0.5, 1.5, 2.5}.
- **Búsqueda aleatoria:** 9 configuraciones uniformes, repetida 10 veces.
- **LLM (`qwen2.5:3b`, temperatura 0):** parte de n = 30, c = 1.5 y propone 8 configuraciones; en cada paso recibe todas las probadas con su costo y su curva de convergencia. Si la respuesta no se puede leer, se usa una configuración aleatoria y se cuenta como falla.

La mejor configuración de cada método se volvió a medir con 5 **semillas nuevas** (20250811–20250815).

| Método | Mejor costo (semillas de ajuste) | Costo en semillas nuevas |
|---|---:|---:|
| Grid search (n = 30, c = 1.5) | 7.96 | 6.96 |
| Búsqueda aleatoria, mediana [P25, P75] de 10 | 6.74 [6.09, 7.32] | 9.84 [6.91, 10.08] |
| LLM (n = 70, c = 1.65) | **4.53** | 10.20 |

![Ajuste de PSO: grid, aleatorio y LLM](fig/tuner_comparison.png)

La búsqueda aleatoria encontró mejores configuraciones que el grid en las semillas de ajuste, pero empeoró en las semillas nuevas: con 5 semillas, elegir la mejor de 9 sobreajusta al ruido. Al LLM le pasó lo mismo, más fuerte: encontró el mejor costo de ajuste de todos (4.53), y en semillas nuevas dio 10.20, peor que el grid (6.96) y que la mediana de la búsqueda aleatoria (9.84). **A igual número de configuraciones, el LLM no le ganó a lo simple.**

**Fallas y costo.** Las 8 respuestas fueron JSON válido y dentro del rango, pero **4 de 8 repitieron una configuración ya probada** (n = 70, c = 1.65): gastó la mitad de su presupuesto. Usó 5.875 tokens de entrada, 581 de salida y 23.6 s; grid y búsqueda aleatoria no usan tokens.

**Interpretabilidad.** Las razones no explican nada. El modelo mantuvo `c` entre 1.65 y 1.8, que según el heatmap es la zona buena, y subió `n` de 40 a 70 en cada paso. Las cuatro razones nuevas repiten casi la misma frase ("equilibrar exploración y explotación") sin mencionar el historial. Cuando n = 50 empeoró (10.34 contra 7.03), siguió subiendo `n` de todas formas. El heatmap muestra lo contrario: con `c` ≥ 1.5, más partículas tienden a empeorar (17.0 con n = 80, c = 1.5); el 4.53 de n = 70 fue probablemente suerte de las 5 semillas, como confirmó el 10.20. En resumen, el modelo persigue el último buen número, no un modelo del problema.

### Complemento: LLM como optimizador directo (opción C)

También le pedimos al LLM resolver directamente un problema de combos de cafetería: maximizar puntaje con presupuesto, 1 plato y 1 bebida obligatorios, a lo sumo un acompañante y un postre, máximo un producto con cafeína, filtros vegetariano o sin lácteos, y $1 de descuento con los cuatro productos. Fueron 30 pedidos de 12 a 64 productos (`code/cafeteria.py`). Un *backtracking* con ramificación y poda encontró el óptimo en 30/30 en menos de 1 ms. El LLM lo encontró en 1/30 [IC Wilson 0.01, 0.17] y dio combos válidos en 8/30, tardando 8–20 s por pedido (37.817 tokens de entrada y 1.021 de salida). Los 30 combos tuvieron exactamente dos productos, igual que el ejemplo del prompt, y el precio que reportó fue incorrecto en 30/30. Sin ese ejemplo (prompt v2) dejó de copiar los dos productos, pero rompió más el presupuesto (18/30 contra 6/30).

![Resultados de la opción C](fig/cafeteria_resultados.png)

## No Free Lunch

- **Rastrigin (multimodal, separable) → PSO.** La población comparte el mejor global y explora varias cuencas a la vez. SA, con una sola trayectoria, queda atrapado en un mínimo local al enfriarse.
- **Rosenbrock (unimodal, no separable, valle curvo) → PSO en baja dimensión, SA en 30D.** Lo que importa es mover las coordenadas acopladas juntas; Hill Climbing, que mueve una a la vez, es el que más sufre.
- **TSP (discreto, con estructura local de aristas) → ACO en 50 ciudades, NN + 2-opt hasta 30.** Una ruta buena está hecha de aristas cortas, y los métodos que usan las distancias (η=1/d en ACO, NN) parten cerca de una buena solución. ACO construye rutas arista por arista y acumula estadística sobre qué aristas aparecen en rutas cortas, que es justo como se descompone el problema.
- **Combos de cafetería (discreto, restricciones acopladas, instancias pequeñas) → búsqueda exacta.** Con el espacio podable, ramificación y poda garantiza el óptimo en milisegundos.
- **Ajuste de PSO (ruidoso, pocas configuraciones) → ningún método domina con 9 configuraciones**: con 5 semillas, la diferencia entre configuraciones buenas es menor que el ruido.

## Where we may have been unfair

- **Definición del presupuesto.** En continuo, una evaluación es una llamada a la función objetivo. En TSP contamos cada ruta completa como una evaluación. Esto castiga a 2-opt, porque en la práctica un movimiento 2-opt se evalúa en O(1) con el cambio de dos aristas; con esa cuenta, NN + 2-opt probablemente habría llegado más lejos con el mismo presupuesto. También favorece a ACO: construir una ruta cuesta O(n²) y ACO tardó ~7 s por corrida en 50 ciudades, contra ~0.1–0.2 s de SA y NN + 2-opt. A igual tiempo de reloj el resultado podría invertirse.
- **Ajuste desigual.** PSO y ACO usaron los parámetros del Studio sin tocar. SA tuvo una calibración pequeña: 6 combinaciones en continuo y 3 valores de enfriamiento en TSP, con semillas 1–3, que no son las de evaluación. Hill Climbing usó un paso del 5 % del rango y reinicio tras 30 intentos, sin ajustar. NN + 2-opt no tiene parámetros. El ajuste favoreció algo a SA, y aun así perdió en Rastrigin y en TSP de 30 y 50 ciudades. El estudio de hiperparámetros muestra que PSO tampoco quedó favorecido: su configuración del Studio (8.0) no es la mejor de la grilla (5.0).
- **Conocimiento del problema.** En TSP, ACO y NN usan la matriz de distancias para construir; SA y las rutas aleatorias no.
- **¿Las baselines tuvieron una oportunidad justa?** Sí: Random Search, Hill Climbing y NN + 2-opt usaron todo el presupuesto (los dos últimos gracias a reinicios). Las rutas aleatorias son débiles por construcción en TSP.
- **Con el LLM.** En la opción B igualamos configuraciones, no costo: el LLM gasta tokens y segundos que grid y búsqueda aleatoria no gastan, pero recibe la curva de convergencia, que ellos no usan. Fue una sola corrida a temperatura 0, mientras la búsqueda aleatoria tuvo 10 repeticiones. En la opción C, el ejemplo del prompt v1 lo sesgó hacia dos productos y usamos un modelo pequeño con un solo intento.

## ¿Se ganaron su lugar las metáforas biológicas?

En parte, pero por la estructura de memoria y no por las hormigas. La ablación lo muestra: el mismo ACO con α=0, que conserva todo lo de "hormiga" (agentes que eligen la siguiente ciudad por cercanía) pero no tiene memoria entre iteraciones, empeora de 576.2 a 890.9 en 50 ciudades, peor incluso que el vecino más cercano solo. Con feromona, las aristas distintas que usa la colonia caen de 457 en la primera iteración a 154 en la última (mediana, 50 ciudades); sin feromona se quedan en 452. Lo que hace funcionar a ACO es una **matriz de frecuencias de aristas, reforzada según la calidad de las rutas y con olvido (evaporación)**: el mismo modelo probabilístico que usaría un algoritmo de estimación de distribuciones sin ninguna metáfora. PSO funciona por algo análogo en otro espacio: guarda **posiciones** (mejor personal y global) en lugar de aristas. Que ACO gane en TSP y PSO en continuo se explica porque la memoria de aristas se ajusta a un problema que se descompone en aristas y la memoria de posiciones a uno que vive en ℝⁿ. No corrimos ABC, así que no podemos decir nada con datos sobre "hormigas contra abejas"; lo que sí podemos defender es que, entre nuestros métodos, las diferencias se explican por la memoria y por el uso de las distancias, no por la biología.