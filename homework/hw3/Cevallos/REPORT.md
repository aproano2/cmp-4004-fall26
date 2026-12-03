# Tarea 3 — Optimización

**Autores**

- Martín Cevallos (00335290)
- Karen Villavicencio (00335621)

**Fecha de entrega**

4 de diciembre de 2026

## 1. Implementación y protocolo

Se compararon GA, SA y ABC en ambos dominios, PSO en continuo y ACO en TSP. GA combina selección, cruce y mutación; PSO utiliza memoria individual y global; ABC explora diferencias entre soluciones; ACO aprende pesos de aristas. SA (recocido simulado) acepta mejoras y, con probabilidad exp(−Δf/T), empeoramientos. Usa perturbaciones gaussianas en continuo e inversión de segmentos en TSP. La temperatura inicial se calibra con 100 propuestas (contabilizadas), con aceptación objetivo inicial aproximada de 0,8 para el incremento mediano positivo; el enfriamiento es geométrico, con Tf/T0 de 10⁻⁸ y 10⁻³, respectivamente. En continuo, el paso se adapta a una aceptación de 0,4.

Rastrigin desplazada y Rosenbrock: D = 2, 10, 30. TSP euclidiano: 20, 30 y 50 ciudades; óptimos obtenidos mediante programación entera. Se añade Rastrigin rotada como diagnóstico.

| Dominio | Presupuesto por tamaño |
|---|---|
| Continuo | 10 000 / 50 000 / 150 000 |
| TSP | 40 000 / 60 000 / 100 000 |

Cada configuración principal usa 20 semillas (0–19) y consume exactamente su presupuesto. `Budget` cuenta cada candidato, incluso mediante diferencias incrementales. Las referencias son búsqueda aleatoria (RS), ascenso local con reinicios (HillClimb-R, minimizando) y vecino más cercano con 2-opt (NN+2opt). Se reporta mediana [Q1; Q3], pruebas Mann–Whitney bilaterales con corrección Holm y curvas con bandas intercuartílicas. Los parámetros principales no se reajustaron con los resultados.

## 2. Marcador del duelo

| Criterio | Continuo | TSP |
|---|---|---|
| Mejor rango medio | ABC (1,83) | ACO, NN+2opt y SA (2,33) |
| RS competitiva | Sí, frente a SA en D=2 | No |
| Mejora significativa sobre referencia local | 9/24 comparaciones | 0/12 al final |

### Continuo

Error final (0* indica ≤10⁻¹²):

| Caso | RandomSearch | HillClimb-R | GA | SA | PSO | ABC |
|---|---|---|---|---|---|---|
| Rastrigin 2 | 0.686 [0.234; 0.918] | 0* [0*; 0*] | 7.15e-08 [1.92e-08; 3.86e-07] | 0.735 [0.563; 1.03] | 0* [0*; 0*] | 0* [0*; 0*] |
| Rastrigin 10 | 63.8 [59.9; 66.3] | 19.9 [16.9; 23.9] | 1.53e-08 [5.44e-09; 3.13e-08] | 30.3 [25.6; 48.3] | 6.96 [5.72; 9.2] | 0* [0*; 0*] |
| Rastrigin 30 | 326 [318; 333] | 159 [152; 170] | 7.43e-08 [3.95e-08; 1.83e-07] | 101 [93.5; 133] | 63.2 [54.2; 86.6] | 0* [0*; 0*] |
| Rosenbrock 2 | 0.0325 [0.0236; 0.0657] | 0.00253 [1.5e-07; 1.55] | 9.34e-05 [2.37e-05; 0.000282] | 0.016 [0.000477; 0.0701] | 3.67e-12 [0*; 1.51e-11] | 0.00635 [0.0027; 0.0192] |
| Rosenbrock 10 | 5.69e+03 [4.14e+03; 7.79e+03] | 0.0167 [0.0145; 1.52] | 3.63 [0.713; 6.61] | 0.674 [0.435; 4.17] | 0.187 [0.155; 0.388] | 0.03 [0.00669; 0.0404] |
| Rosenbrock 30 | 3.12e+05 [2.44e+05; 3.56e+05] | 2.45 [2.19; 3.05] | 70.4 [18.1; 74.1] | 18.4 [16.8; 20.3] | 5.42 [1.04; 13.8] | 0.0153 [0.00457; 0.0392] |

![Convergencia continua](fig/convergence_continuous.png)

**La búsqueda aleatoria compite con SA en D=2:** no hay diferencia significativa en ninguna de las dos funciones. Las otras 22 comparaciones de metaheurísticas frente a RS favorecen a las primeras. Frente a HillClimb-R, 9 mejoran, 8 no difieren significativamente y 7 empeoran. ABC lidera el rango medio, seguido por PSO.

### TSP

Brecha porcentual respecto al óptimo:

| Caso | RandomSearch | NN+2opt | GA | SA | ACO | ABC |
|---|---|---|---|---|---|---|
| Tsp 20 | 72.8 [69.5; 75.5] | 0 [0; 0] | 0.455 [0; 1.72] | 0 [0; 0] | 0 [0; 0] | 0 [0; 0] |
| Tsp 30 | 168 [163; 173] | 0 [0; 0] | 2.88 [0; 12] | 0 [0; 0] | 0 [0; 0] | 0 [0; 0] |
| Tsp 50 | 265 [260; 269] | 0 [0; 0] | 6.7 [3.82; 9.99] | 0 [0; 1.87] | 0 [0; 0] | 0.385 [0; 2.59] |

![Convergencia TSP](fig/convergence_tsp.png)

NN+2opt y ACO alcanzan el óptimo en las 20 semillas de cada tamaño; SA lo alcanza en 18, 16 y 12, respectivamente. ACO llega significativamente antes que NN+2opt en 20 y 50 ciudades. RS queda muy lejos del óptimo. En cinco instancias adicionales por tamaño (10 semillas), ACO supera a NN+2opt en tres de cinco casos de 50 ciudades; sus brechas medias de medianas son 0,43% y 1,39%. No basta para generalizar estadísticamente.

## 3. Hiperparámetros de PSO

Rejilla de 75 configuraciones por función en D=10: w ∈ {0,4; 0,6; 0,729; 0,9; 1}, c1=c2 ∈ {0,5; 1; 1,49445; 2; 2,5} y población ∈ {20; 40; 80}. Cinco semillas independientes (1000–1004), 50 000 evaluaciones por ejecución, 750 ejecuciones.

| Función | Configuración | w | c | Población | Mediana [Q1; Q3] |
|---|---|---|---|---|---|
| Rastrigin | Mejor | 0,729 | 2 | 20 | 0,99 [0,99; 1] |
| Rastrigin | Original | 0,729 | 1,49445 | 40 | 9 [6; 11] |
| Rosenbrock | Mejor | 0,9 | 0,5 | 80 | 0,026 [0,0094; 0,64] |
| Rosenbrock | Original | 0,729 | 1,49445 | 40 | 0,23 [0,21; 0,24] |

![Mapa de calor PSO](fig/hparam_pso_heatmap.png)

La interacción w×c explica 27–34% de la variación del logaritmo del error; w explica 18–25% y la población solo 1–3%. La variación residual (21–33%) limita la selección con cinco semillas. Al repetir los ganadores con 20 semillas en las tres dimensiones, el ajuste mejora significativamente un caso y empeora dos. Tabla completa: `results/hparam_pso_table.csv`.

## 4. No Free Lunch y diagnóstico

ABC y GA aprovechan la separabilidad de Rastrigin; un ascenso local por coordenadas también alcanza el óptimo numérico. Al rotar la función, pierden esa ventaja y PSO obtiene las mejores medianas en D=10 y 30. Rosenbrock presenta un valle estrecho con variables acopladas: ABC destaca en D=30, pero el ascenso local es competitivo. SA permite escapar de mínimos locales, aunque su enfriamiento y vecindario no garantizan una exploración eficaz. En TSP, ACO aprovecha la estructura discreta de aristas y 2-opt la geometría de las rutas.

![Diagnóstico de separabilidad](fig/separability_rastrigin.png)

![Ablación ACO](fig/ablation_aco.png)

Sin memoria de feromonas o sin información de distancias, ACO empeora notablemente: en 50 ciudades las brechas medianas suben de 0% a 46,2% y 128,5%, respectivamente.

## 5. Dónde pudimos ser injustos

Una evaluación incremental de TSP cuesta menos que una completa; igualar candidatos no iguala tiempo. ACO y NN consultan distancias sin cargo adicional. Los parámetros originales no tienen igual madurez; solo PSO recibió un estudio sistemático, separado del duelo. El ascenso local inicial mueve todas las coordenadas y queda desfavorecido en problemas separables; el diagnóstico posterior lo confirma. También se probó SA con aceptación objetivo 0,2 después de observar los datos: no difiere significativamente del SA original, aunque sí supera a RS en Rosenbrock D=2. Las instancias y presupuestos limitan la generalización. La entrega incorpora el contador `Budget` del studio de semana 11. El adaptador registra cada candidato evaluado, incluso en lotes y mediante diferencias de 2-opt. Los CSV de las partes 1 y 2 corresponden a la ejecución original.

**Verificación de SA.** Con el código de la entrega pasaron las seis pruebas de `code/test_core.py`. Repetimos 570 corridas con las semillas y presupuestos de los CSV: 240 del duelo principal, 180 del diagnóstico continuo y 150 de las instancias adicionales de TSP. Coincidieron el presupuesto consumido, la mejor solución y su valor objetivo, con tolerancia numérica para continuo. La mayor diferencia absoluta en el valor objetivo fue de 1,71 × 10⁻¹³ en continuo y de cero en TSP.

## 6. Brazo LLM (opción B)

Usamos Qwen2.5:3B en Ollama como ajustador de PSO para medir si el historial de convergencia ayuda a elegir hiperparámetros con pocas pruebas. En Rastrigin desplazada y Rosenbrock (D=10) se fija la población en 40 y se construye un catálogo de 25 pares de inercia w y aceleración c=c1=c2. La rejilla recorre un subconjunto 3×3 que cubre los extremos y el valor central de referencia. La búsqueda aleatoria toma nueve pares distintos del catálogo. El LLM elige también nueve, uno por llamada, y después de cada prueba recibe las medianas a 500, 5 000, 25 000 y 50 000 evaluaciones. Una propuesta inválida activa una elección aleatoria entre las opciones restantes y se contabiliza. Cada método prueba nueve configuraciones con las mismas cinco semillas y 50 000 evaluaciones por corrida. El ganador de cada método se selecciona por mediana de ajuste y se prueba con diez semillas nuevas.

| Función | Rejilla | Aleatoria | LLM + PSO |
|---|---:|---:|---:|
| Rastrigin | 8,955 [7,213–14,427] | 2,985 [1,412–2,985] | 2,985 [1,412–2,985] |
| Rosenbrock | 0,177 [0,152–0,580] | 8,311 [7,838–61,685] | 0,608 [0,005–3,228] |

Los valores son medianas [Q1–Q3] del error final en las diez semillas nuevas. En Rastrigin, la búsqueda aleatoria y el método híbrido seleccionaron el mismo par (0,9; 1,0), que en el híbrido salió del respaldo aleatorio. En Rosenbrock, el modelo sí propuso el par ganador durante el ajuste (0,9; 0,5). La aceleración baja podría reducir las correcciones bruscas en el valle estrecho. El modelo justificó esa elección como una combinación aún sin explorar. Su mediana de ajuste fue 0,046 y subió a 0,608 en semillas nuevas, donde la rejilla obtuvo menor error mediano. Solo se ejecutó una búsqueda por método y función en D=10, así que este resultado depende de la muestra de configuraciones y no establece superioridad general.

**Interpretabilidad.** Para Rosenbrock, Qwen propuso el par ganador del ajuste (w = 0,9, c = 0,5) porque aún quedaba por explorar. El historial y el catálogo permiten rastrear esa decisión, aunque la respuesta del modelo aporta poca información sobre por qué funcionaría el par. Una aceleración baja podría reducir los cambios bruscos de dirección en el valle estrecho de Rosenbrock. Esa es una hipótesis sobre PSO que se podría probar variando c con w fijo. En semillas nuevas, la rejilla consiguió un error mediano menor. En Rastrigin, el par ganador del método híbrido salió del respaldo aleatorio.

### Duel Scorecard del ajuste

| Eje | Clásico (rejilla / aleatoria) | LLM + PSO | Evidencia |
|---|---|---|---|
| Calidad | Medianas de la tabla anterior | Empata con aleatoria en Rastrigin. Queda entre rejilla y aleatoria en Rosenbrock | `results/llm_pso_summary.csv` |
| Garantía | La rejilla cubre sus nueve puntos. PSO carece de garantía de óptimo en este presupuesto | El validador asegura nueve configuraciones distintas. PSO conserva la misma limitación | `code/tune_pso.py` |
| Costo | 2,25 millones de evaluaciones de ajuste por método y función | Igual presupuesto, más 15 622 tokens de entrada y 1 027 de salida entre ambas funciones | `results/llm_pso_summary.csv` |
| Latencia | 1,05–1,10 s de PSO durante el ajuste por método y función | 1,35–1,38 s de PSO más 26,42 s de llamadas en Rastrigin y 23,64 s en Rosenbrock | `results/llm_pso_summary.csv` |
| Reproducibilidad | Semillas fijadas | Respuestas completas guardadas para repetir la secuencia con `--replay` | `.llm_cache/` |
| Escalamiento | Duelo clásico medido en D=2, 10 y 30 | Ajuste medido solo en D=10 | `fig/convergence_continuous.png` |
| Interpretabilidad | Se conoce el par elegido y su error por semilla | Las respuestas dan razones auditables. Algunas confundieron los parámetros, por lo que se usan los valores del catálogo asociados al ID | `.llm_cache/` |
| Fallos | Ninguna configuración inválida durante la selección | 4 de 18 llamadas propusieron el ID 25, fuera del rango 0–24. Se aplicó el respaldo previsto | `.llm_cache/` |

## 7. ¿Aportan las metáforas biológicas?

En TSP, ACO obtuvo mejores resultados que ABC en las instancias de 50 ciudades del duelo principal. La ablación ayuda a explicar esa ventaja: cuando se eliminó la memoria de feromonas, la brecha mediana de ACO subió de 0 % a 46,2 %. Las feromonas permiten recordar aristas de rutas prometedoras y las distancias orientan la construcción de rutas nuevas. La metáfora de las hormigas dio una forma de organizar esa memoria. Lo que explica el resultado medido es cómo se usa esa información para resolver el TSP.

## Reproducción

`pip install -r code/requirements.txt` y `bash code/run_all.sh`. Datos por semilla y configuración en `results/*_final.csv`; curvas en `results/*_traces.csv`. Las figuras conservan sus etiquetas originales en inglés.

Para reproducir la opción B con las respuestas guardadas, ejecutar `python3 code/tune_pso.py --replay`. Omitir `--replay` para una nueva ejecución con Qwen2.5:3B servido por Ollama. `python3 code/summarize_tuning.py` resume los CSV.
