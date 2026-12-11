# Estudio de hiperparámetros del GA

Mediana [Q1, Q3] de 5 semillas. Menor es mejor. Grilla separada de la corrida principal.

## rastrigin 10

| pop / pmut | 0.01 | 0.05 | 0.1 | 0.2 |
|---|---|---|---|---|
| 20 | 0.0002118 [1.834e-05, 0.0002175] | 2.842e-14 [1.421e-14, 2.842e-14] | 0.001047 [0.0007752, 0.001223] | 0.1931 [0.1853, 0.4947] |
| 50 | 9.965e-06 [4.212e-06, 9.171e-05] | 5.684e-14 [2.842e-14, 2.842e-13] | 0.1834 [0.1406, 0.3953] | 4.104 [3.363, 4.612] |
| 100 | 0 [0, 0] | 1.344e-11 [4.306e-12, 3.396e-10] | 4.125 [3.209, 4.468] | 9.596 [8.367, 10.98] |
| 200 | 0 [0, 0] | 0.005971 [0.00383, 1.153] | 7.706 [7.346, 9.236] | 13.29 [12.47, 13.6] |

Variación descriptiva de medianas marginales: pop=3.855; pmut=6.850. IQR mediano entre semillas=0.128. La variación mayor corresponde a pmut. El mínimo de la grilla fue pop=100, pmut=0.01 (mediana 0). pop mostró una variación mayor que el IQR típico entre semillas; pmut mostró una variación mayor que el IQR típico entre semillas. Estas magnitudes describen sensibilidad y dispersión; no son una prueba de significancia ni permiten concluir que un parámetro no importa. No se cambian los defaults con estos resultados.

## tsp 30

| pop / pmut | 0.01 | 0.05 | 0.1 | 0.2 |
|---|---|---|---|---|
| 20 | 572.1 [569.9, 573] | 479 [478.9, 498.4] | 496 [481.4, 500] | 505.5 [481.3, 510] |
| 50 | 560.2 [527.7, 560.3] | 498.1 [476, 498.3] | 484.9 [481.3, 491.6] | 473.9 [473.9, 474] |
| 100 | 498.4 [487.9, 501.2] | 474.6 [473.9, 497.1] | 481.4 [475.8, 493.8] | 478.9 [475.8, 510.2] |
| 200 | 503.8 [497.6, 545.9] | 496.6 [476, 507] | 481.4 [478.9, 491.2] | 494.8 [475.8, 501.6] |

Variación descriptiva de medianas marginales: pop=20.585; pmut=48.820. IQR mediano entre semillas=20.855. La variación mayor corresponde a pmut. El mínimo de la grilla fue pop=50, pmut=0.2 (mediana 473.9). Para pop, el efecto marginal no superó la dispersión típica entre semillas; no hay evidencia descriptiva clara de importancia con estas 5 semillas; pmut mostró una variación mayor que el IQR típico entre semillas. Estas magnitudes describen sensibilidad y dispersión; no son una prueba de significancia ni permiten concluir que un parámetro no importa. No se cambian los defaults con estos resultados.

