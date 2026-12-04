# Resumen numérico del HW3 (generado por code/resumen.py)

## Tabla compacta: mediana de 10 semillas (en negrita la mejor de cada fila; — = no aplica)

| problema | ga | sa | pso | abc | aco | aleatoria | hill_climbing | nn_2opt |
|---|---|---|---|---|---|---|---|---|
| rastrigin 2 | **0** | 0.0548 | **0** | **0** | — | 0.201 | 1.6e-10 | — |
| rastrigin 10 | 4.3e-14 | 34.6 | 2.49 | **0** | — | 57.2 | 12.4 | — |
| rastrigin 30 | 9.1 | 249.4 | 31.8 | **9.0e-11** | — | 308.2 | 111.9 | — |
| rosenbrock 2 | 0.00168 | 0.00425 | **4.1e-27** | 0.00241 | — | 0.00882 | 1.0e-10 | — |
| rosenbrock 10 | 5.46 | 114.0 | 1.51 | 0.0892 | — | 1392.2 | **0.00104** | — |
| rosenbrock 30 | 58.7 | 3170.6 | 19.5 | 1.18 | — | 6.48e+04 | **0.0201** | — |
| tsp 20 | 371.4 | **368.8** | — | — | **368.8** | 662.1 | — | **368.8** |
| tsp 30 | 487.4 | **473.9** | — | — | 475.9 | 1042.3 | — | 473.9 |
| tsp 50 | 628.1 | 586.0 | — | — | **576.2** | 1961.8 | — | **576.2** |

## Comparación principal (mediana [Q1, Q3] de 10 semillas; media ± desv.)

### rastrigin 2

| método | mediana [Q1, Q3] | media ± desv. | éxitos |
|---|---|---|---|
| abc | 0 [0, 0] | 0 ± 0 | 10/10 |
| ga | 0 [0, 0] | 7.6e-06 ± 2.4e-05 | 9/10 |
| pso | 0 [0, 0] | 0 ± 0 | 10/10 |
| hill_climbing | 1.6e-10 [9.4e-11, 4.4e-10] | 3.2e-10 ± 3.3e-10 | 10/10 |
| sa | 0.0548 [0.0363, 0.0616] | 0.0524 ± 0.0325 | 0/10 |
| aleatoria | 0.201 [0.054, 0.55] | 0.31 ± 0.317 | 0/10 |

### rastrigin 10

| método | mediana [Q1, Q3] | media ± desv. | éxitos |
|---|---|---|---|
| abc | 0 [0, 1.1e-14] | 5.7e-15 ± 9.9e-15 | 10/10 |
| ga | 4.3e-14 [7.1e-15, 3.9e-13] | 5.2e-13 ± 1.1e-12 | 10/10 |
| pso | 2.49 [1.99, 2.98] | 2.59 ± 1.26 | 0/10 |
| hill_climbing | 12.4 [11.9, 14.9] | 13 ± 2.27 | 0/10 |
| sa | 34.6 [30.1, 37.2] | 34.2 ± 5.73 | 0/10 |
| aleatoria | 57.2 [53.8, 62.5] | 57.9 ± 5.61 | 0/10 |

### rastrigin 30

| método | mediana [Q1, Q3] | media ± desv. | éxitos |
|---|---|---|---|
| abc | 9.0e-11 [2.3e-11, 2.0e-10] | 3.1e-10 ± 5.0e-10 | 10/10 |
| ga | 9.1 [8.43, 9.69] | 9.36 ± 1.24 | 0/10 |
| pso | 31.8 [27.4, 40.5] | 35.4 ± 12.9 | 0/10 |
| hill_climbing | 111.9 [108.9, 122.6] | 113.4 ± 14.3 | 0/10 |
| sa | 249.4 [230.2, 267.6] | 248.1 ± 24.6 | 0/10 |
| aleatoria | 308.2 [302.2, 312.1] | 305.7 ± 12.6 | 0/10 |

### rosenbrock 2

| método | mediana [Q1, Q3] | media ± desv. | éxitos |
|---|---|---|---|
| pso | 4.1e-27 [4.2e-28, 1.5e-26] | 2.0e-25 ± 5.9e-25 | 10/10 |
| hill_climbing | 1.0e-10 [6.6e-11, 5.6e-10] | 1.1e-09 ± 2.0e-09 | 10/10 |
| ga | 0.00168 [2.3e-05, 0.0583] | 0.0357 ± 0.0601 | 2/10 |
| abc | 0.00241 [0.00163, 0.00437] | 0.00347 ± 0.00292 | 0/10 |
| sa | 0.00425 [0.00169, 0.00891] | 0.00612 ± 0.00637 | 0/10 |
| aleatoria | 0.00882 [0.00287, 0.0134] | 0.0101 ± 0.00915 | 0/10 |

### rosenbrock 10

| método | mediana [Q1, Q3] | media ± desv. | éxitos |
|---|---|---|---|
| hill_climbing | 0.00104 [8.4e-04, 0.00124] | 0.417 ± 1.26 | 0/10 |
| abc | 0.0892 [0.0557, 0.13] | 0.0974 ± 0.0509 | 0/10 |
| pso | 1.51 [1.1, 1.78] | 1.42 ± 0.564 | 0/10 |
| ga | 5.46 [2.68, 5.62] | 4.03 ± 2.39 | 0/10 |
| sa | 114.0 [104.0, 132.3] | 118.6 ± 29.8 | 0/10 |
| aleatoria | 1392.2 [1060.7, 1709.2] | 1504.3 ± 655.7 | 0/10 |

### rosenbrock 30

| método | mediana [Q1, Q3] | media ± desv. | éxitos |
|---|---|---|---|
| hill_climbing | 0.0201 [0.0184, 0.028] | 0.815 ± 1.68 | 0/10 |
| abc | 1.18 [0.85, 1.42] | 1.23 ± 0.599 | 0/10 |
| pso | 19.5 [17.7, 71.1] | 38.6 ± 28.4 | 0/10 |
| ga | 58.7 [29.9, 89.1] | 60.8 ± 31.9 | 0/10 |
| sa | 3170.6 [2654.5, 3615.4] | 3104.9 ± 625.5 | 0/10 |
| aleatoria | 6.48e+04 [6.24e+04, 7.32e+04] | 6.77e+04 ± 7903.3 | 0/10 |

### tsp 20

| método | mediana [Q1, Q3] | media ± desv. | éxitos |
|---|---|---|---|
| aco | 368.8 [368.8, 368.8] | 368.8 ± 0 | 10/10 |
| nn_2opt | 368.8 [368.8, 368.8] | 368.8 ± 0 | 10/10 |
| sa | 368.8 [368.8, 368.8] | 368.8 ± 0 | 10/10 |
| ga | 371.4 [368.8, 374.1] | 371.4 ± 2.76 | 5/10 |
| aleatoria | 662.1 [655.8, 672.2] | 666.0 ± 19.1 | 0/10 |

### tsp 30

| método | mediana [Q1, Q3] | media ± desv. | éxitos |
|---|---|---|---|
| sa | 473.9 [473.8, 473.9] | 475.4 ± 3.15 | 8/10 |
| nn_2opt | 473.9 [473.8, 474.0] | 474.1 ± 0.6 | 9/10 |
| aco | 475.9 [474.7, 476.1] | 475.7 ± 1.21 | 1/10 |
| ga | 487.4 [474.5, 498.2] | 488.0 ± 13.8 | 3/10 |
| aleatoria | 1042.3 [1003.9, 1051.7] | 1029.2 ± 44.9 | 0/10 |

### tsp 50

| método | mediana [Q1, Q3] | media ± desv. | éxitos |
|---|---|---|---|
| aco | 576.2 [576.2, 576.2] | 576.2 ± 1.2e-13 | 10/10 |
| nn_2opt | 576.2 [576.2, 578.4] | 577.5 ± 2.22 | 7/10 |
| sa | 586.0 [583.1, 588.8] | 585.8 ± 4.47 | 0/10 |
| ga | 628.1 [618.7, 638.8] | 629.2 ± 25.1 | 0/10 |
| aleatoria | 1961.8 [1932.3, 1983.5] | 1952.0 ± 38.7 | 0/10 |

Éxito: valor ≤ 1e-6 en continuo (óptimo 0); en TSP, a ≤ 0.1 % del mejor tour visto en todas las corridas (no tenemos el óptimo demostrado).

| método | tiempo mediano por corrida (s) | p95 (s) |
|---|---|---|
| ga | 2.05 | 13.92 |
| sa | 1.15 | 5.08 |
| pso | 0.93 | 3.24 |
| abc | 2.63 | 8.43 |
| aco | 25.24 | 72.60 |
| aleatoria | 0.83 | 3.71 |
| hill_climbing | 1.33 | 4.55 |
| nn_2opt | 0.42 | 0.73 |

### Posición de las baselines (1 = mejor mediana)

| problema | aleatoria | heurística |
|---|---|---|
| rastrigin 2 | 6/6 | 4/6 |
| rastrigin 10 | 6/6 | 4/6 |
| rastrigin 30 | 6/6 | 4/6 |
| rosenbrock 2 | 6/6 | 2/6 |
| rosenbrock 10 | 6/6 | 1/6 |
| rosenbrock 30 | 6/6 | 1/6 |
| tsp 20 | 5/5 | 2/5 |
| tsp 30 | 5/5 | 2/5 |
| tsp 50 | 5/5 | 2/5 |

## Pruebas de Mann-Whitney (dos colas, 10 contra 10 semillas)

p del ganador por mediana contra el segundo, y de la baseline heurística contra la mejor metaheurística. p < 0.05 = diferencia significativa.

| problema | ganador | segundo | p | baseline heurística vs mejor metaheurística | p |
|---|---|---|---|---|---|
| rastrigin 2 | abc | ga | 0.17 | hill_climbing vs abc | 6.4e-05 |
| rastrigin 10 | abc | ga | 0.019 | hill_climbing vs abc | 0.00013 |
| rastrigin 30 | abc | ga | 0.00018 | hill_climbing vs abc | 0.00018 |
| rosenbrock 2 | pso | hill_climbing | 0.00018 | hill_climbing vs pso | 0.00018 |
| rosenbrock 10 | hill_climbing | abc | 0.021 | hill_climbing vs abc | 0.021 |
| rosenbrock 30 | hill_climbing | abc | 0.026 | hill_climbing vs abc | 0.026 |
| tsp 20 | aco | nn_2opt | 1 (idénticos) | nn_2opt vs aco | 1 (idénticos) |
| tsp 30 | sa | nn_2opt | 0.57 | nn_2opt vs sa | 0.57 |
| tsp 50 | aco | nn_2opt | 0.0021 | nn_2opt vs aco | 0.0021 |

## Estudio de hiperparámetros: qué parte de la varianza explica cada factor

ANOVA de dos vías con réplicas sobre log10(valor + 1e-12), 5 semillas por celda.

| problema | población | mutación | interacción | ruido entre semillas |
|---|---|---|---|---|
| rastrigin | 2 % | 69 % | 25 % | 4 % |
| tsp | 6 % | 46 % | 13 % | 35 % |

## Escalado en TSP: 4 tamaños × 10 instancias (presupuesto 1 000 × n)

Brecha (%) contra el mejor tour visto en cada instancia: mediana [Q1, Q3]. Las construcciones (vecino más cercano y las heurísticas del brazo LLM) no hacen búsqueda.

| método | n = 20 | n = 30 | n = 50 | n = 100 | tiempo mediano n = 100 (s) |
|---|---|---|---|---|---|
| aco | 0.0 [0.0, 0.0] | 0.1 [0.0, 0.8] | 0.5 [0.1, 1.3] | 1.0 [0.1, 2.0] | 270.57 |
| nn_2opt | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.3] | 0.6 [0.0, 1.6] | 1.0 [0.0, 2.0] | 1.89 |
| sa | 0.0 [0.0, 0.5] | 0.1 [0.0, 0.8] | 1.4 [0.1, 4.3] | 2.9 [0.6, 3.9] | 3.05 |
| ga_parametrico_mejor | 10.2 [7.1, 14.6] | 9.6 [4.8, 12.3] | 7.1 [5.0, 10.0] | 7.9 [7.1, 9.9] | 0.20 |
| aleatoria_parametrica_mejor | 5.9 [3.1, 8.9] | 6.5 [4.8, 8.9] | 8.5 [7.8, 10.0] | 11.4 [9.7, 12.4] | 0.19 |
| funsearch_llm_mejor | 10.0 [3.2, 18.2] | 14.4 [11.8, 17.6] | 18.6 [14.2, 20.5] | 20.0 [17.8, 21.4] | 0.26 |
| vecino_cercano | 12.3 [7.5, 23.2] | 16.9 [13.6, 21.7] | 24.7 [19.8, 28.8] | 21.9 [18.5, 25.8] | 0.03 |
| ga | 2.6 [1.6, 3.9] | 3.3 [1.3, 5.2] | 11.6 [9.3, 14.4] | 26.1 [22.9, 28.9] | 5.64 |
| aleatoria | 77.3 [64.8, 83.9] | 133.3 [124.9, 141.2] | 254.8 [235.5, 260.9] | 429.7 [418.7, 438.5] | 2.20 |

## Rastrigin 10 original, rotada y desplazada (100 000 evaluaciones, 10 semillas)

| método | original | rotada | desplazada |
|---|---|---|---|
| abc | 0 [0, 1.1e-14] | 23.6 [22.5, 27.4] | 0 [0, 1.4e-14] |
| ga | 4.3e-14 [7.1e-15, 3.9e-13] | 9.45 [8.95, 12.7] | 9.9e-14 [4.3e-14, 1.4e-13] |
| pso | 2.49 [1.99, 2.98] | 12.4 [10.4, 17.7] | 2.98 [2.98, 4.97] |
| sa | 34.6 [30.1, 37.2] | 35.6 [33.3, 37.4] | 32.9 [29.6, 39] |
| hill_climbing | 12.4 [11.9, 14.9] | 14.4 [10.4, 15.9] | 12.9 [11.2, 14.4] |
| aleatoria | 57.2 [53.8, 62.5] | 58.2 [53.7, 60.9] | 59.2 [53.6, 60.4] |

## Brazo LLM (opción A): 40 heurísticas candidatas por corrida, 10 semillas

Largo medio de tour (menor es mejor). Entrenamiento: 5 instancias n=30. Validación: 10 instancias n=50 no vistas. Benchmark: las 3 instancias del duelo.

| brazo | entrenamiento | validación | TSP 20 | TSP 30 | TSP 50 |
|---|---|---|---|---|---|
| funsearch_llm | 541.9 [541.9, 541.9] | 683.5 [683.5, 683.5] | 405.8 [405.8, 405.8] | 526.4 [526.4, 526.4] | 718.0 [718.0, 718.0] |
| ga_parametrico | 481.2 [473.4, 501.4] | 639.8 [634.8, 663.7] | 428.6 [420.7, 430.1] | 525.2 [500.1, 532.1] | 617.1 [612.9, 628.2] |
| aleatoria_parametrica | 478.4 [475.2, 482.5] | 629.3 [625.2, 637.0] | 412.4 [379.1, 429.8] | 526.8 [496.0, 536.4] | 613.6 [607.5, 627.2] |
| vecino_cercano | 541.9 | 683.5 | 405.8 | 526.4 | 718.0 |

Corridas del LLM que mejoraron al vecino más cercano en entrenamiento: 1/10.

### Tasa de compilación y fallos (390 programas generados)

| estado | n | % |
|---|---|---|
| ok | 324 | 83.1 % |
| salida_invalida | 26 | 6.7 % |
| error_ejecucion | 25 | 6.4 % |
| error_sintaxis | 11 | 2.8 % |
| no_determinista | 2 | 0.5 % |
| rechazado | 1 | 0.3 % |
| error_llm | 1 | 0.3 % |

Programas válidos que superan al vecino más cercano: 5/324.

### Costo

Tokens de entrada: 172277 · tokens de salida: 53680 · tiempo de generación: 3920 s (10.1 s por llamada, mediana 4.2 s). Por corrida: 22596 tokens y 392 s de LLM.
