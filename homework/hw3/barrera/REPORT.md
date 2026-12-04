# Duelo 3: Optimización, una comparación justa

**Kevin Barrera (00333576), Juan Pablo Bastidas (00334808), Ayelén Jaramillo (00335334), Antonio Muñoz (00330788)** · CMP 4004 Inteligencia Artificial · USFQ, Otoño 2026

**Qué se hizo.**
- **Algoritmos.** Desde cero, sin partir del studio (escritos con IA, ver `AI_LOG.md`). GA (real; OX + inversión en TSP), SA y ABC discreto para TSP. Adaptados del studio 11 que es sobre PSO, ABC continuo y ACO. Líneas base son del random search (RS), hill climbing con reinicios (HC) y vecino más cercano + 2-opt con reinicios (NN+2opt).
- **Problemas.** Rastrigin y Rosenbrock (d = 2, 10, 30); TSP euclidiano (n = 20, 30, 50; una instancia por tamaño).
- **Presupuesto** (`Budget` de la semana 11). 5 000·d evaluaciones en continuo y 1 000·n tours en TSP. Una evaluación es puntuar una solución completa; el 2-opt también paga una por cada movimiento que prueba. Un test verifica que los 12 algoritmos gastan exactamente el tope.
- **Semillas.** 20 por configuración (1 080 corridas). Reportamos mediana (IQR) por las colas largas (PSO en Rosenbrock-30: media 5 629 ± 17 055, mediana 21,6) y comparamos con Mann–Whitney (`results/stats_tests.csv`).
- **Éxito.** Rastrigin f < 0,5; Rosenbrock f < 10⁻²; TSP a ≤ 1 % del mejor tour conocido (300 reinicios de 2-opt + Or-opt). El umbral de Rastrigin se corrigió (§7).

## 1. Duel Scorecard

| Eje | Metaheurísticas (GA, SA, PSO, ABC, ACO) | Líneas base (RS · HC / NN+2opt) | LLM: FunSearch | GA sobre parámetros | Evidencia |
|---|---|---|---|---|---|
| **Corrección** (éxito) | Continuo: ABC 89/120, GA 42, PSO 40, SA 15. TSP: ACO 53/60, ABC 36, SA 32, GA 19 | HC 30/120 · NN+2opt 41/60 · RS 14/120 y 0/60 | 197/245 muestras corren; 3 mejoran a NN; 1/5 corridas termina mejor que NN | 10/10 semillas mejoran a NN | `summary_bakeoff.csv` |
| **Garantía** | Presupuesto respetado y solución válida | RS: óptimo con presupuesto infinito; 2-opt: óptimo local | Tour siempre válido (esqueleto) | Igual | tests |
| **Costo** | Igual por construcción | Igual | 50 evaluaciones + 119 769 tokens | 50 evaluaciones, 0 tokens | `llm_samples.csv` |
| **Latencia** por corrida (mediana / p95) | PSO 0,19 / 0,64 s · ABC 0,61 / 1,8 s · GA 1,3 / 4,1 s · ACO 2,9 / 8,7 s | RS 0,23 / 0,69 s · NN+2opt 0,25 / 0,44 s | 1,5 / 2,0 s por llamada; ~105 s por corrida | 3,0 s (B = 50) · 21 s (B = 500), misma laptop | `bakeoff_runs.csv` |
| **Reproducibilidad** | Misma semilla, mismo resultado (test); varianza en Tabla 2 | NN+2opt: mismo tour en 17/20 semillas (TSP-30) | 5 corridas → 2 heurísticas finales distintas; 30 programas repetidos | 0,914 ± 0,007 (10 semillas) | tests |
| **Escalamiento** | Fig. 3: en TSP todos menos el ACO se degradan de n = 30 a 50 | RS: brecha de 87 % a 196 % | Mejor corrida: 0,96 / 0,94 / 1,00 en n = 20 / 30 / 50 | 0,91 / 0,90 / 0,94 (medianas) | Fig. 3, 7 |
| **Interpretabilidad** | Un vector o un tour | 2-opt: certificado de óptimo local | Código legible (§6) | 4 pesos con nombre | §6 |
| **Modo de falla** | Silencioso: estancamiento (SA en Rastrigin-2: mínimo local en 16/20 semillas); PSO diverge (2/20, Rosenbrock-30) | RS empeora exponencialmente con d | Ruidoso: 48 fallas, todas atrapadas. Silencioso: 137 programas que corren y son peores que NN | Ninguna falla | Fig. 3, 6 |

## 2. Resultados con presupuesto igual

**Tabla 2.** Mediana (IQR), 20 semillas. Continuo: f(x) final ("0" = < 10⁻⁹). TSP: brecha (%) contra el mejor conocido. Negrita: mejor mediana.

| Config. | GA | SA | PSO / ACO | ABC | RS | HC / NN+2opt |
|---|---|---|---|---|---|---|
| Rastrigin d=2 | 0,0053 (0,0015–0,019) | 0,995 (0,59–1,4) | **0** | **0** | 0,49 (0,17–0,84) | **0** (0–0,995) |
| Rastrigin d=10 | 1,69 (1,02–1,95) | 10,8 (9,7–11,8) | 4,48 (2,74–5,47) | **0** | 61,9 (57,3–68,2) | 16,4 (13,7–20,1) |
| Rastrigin d=30 | 8,81 (6,96–9,80) | 39,8 (30,6–42,0) | 54,2 (35,8–64,9) | **0** | 315 (304–328) | 121 (105–132) |
| Rosenbrock d=2 | 0,0014 (0,0009–0,0028) | 0,0040 (5·10⁻⁵–0,016) | **0** | 0,0049 (0,0019–0,011) | 0,050 (0,016–0,090) | 5·10⁻⁵ (2·10⁻⁵–0,0016) |
| Rosenbrock d=10 | 7,40 (6,27–8,19) | 0,98 (0,29–2,48) | 1,79 (1,06–2,52) | 0,027 (0,015–0,068) | 5 899 (4 765–7 345) | **0,012** (0,011–4,0) |
| Rosenbrock d=30 | 29,8 (28,7–85,0) | 21,9 (19,6–23,7) | 21,6 (19,0–84,4) | **0,0099** (0,0026–0,064) | 3,4·10⁵ | 5,11 (3,98–7,16) |
| TSP n=20 | **0** (0–5,2) | **0** | **0** | **0** | 86,7 (82,6–91,6) | **0** |
| TSP n=30 | 1,51 (1,24–3,55) | 0,74 (0,55–2,02) | 0,23 (0,23–0,28) | 0,37 (0,23–0,88) | 117 (114–119) | **0,21** (0,21–0,21) |
| TSP n=50 | 4,36 (2,77–6,02) | 1,62 (1,36–2,36) | **0,74** (0,48–1,19) | 2,97 (2,21–3,94) | 196 (191–198) | 2,23 (1,65–4,31) |

> **Random search fue competitivo y lo decimos primero.** En Rastrigin d = 2, nuestro SA **pierde contra random search**: mediana 0,995 contra 0,49, éxito 20 % contra 50 % (p = 0,015). Con 10 000 muestras en 2 dimensiones RS cubre la caja; el SA, una sola trayectoria, se congela en un mínimo local (16 de 20 semillas). En ninguna otra configuración RS se acerca. **La línea base heurística empató o ganó dos veces:** HC empata con el ABC en Rosenbrock-10 (0,012 contra 0,027; p = 0,83) y NN+2opt le **gana** al ACO en TSP-30 (0,21 % contra 0,23 %; p = 0,012). En TSP-20, cinco de seis métodos encuentran el óptimo.

## 3. Convergencia

![Convergencia continua](fig/fig1_convergence_continuous.png)

**Figura 1.** Mejor valor contra **evaluaciones**; mediana y banda IQR. GA-tuned: §4.

![Convergencia TSP](fig/fig2_convergence_tsp.png)

**Figura 2.** TSP, en brecha (%).

El orden depende del presupuesto: en TSP, ACO y NN+2opt arrancan con 10–30 % de brecha y GA, SA y ABC con ~200 %; con 1 000 evaluaciones la tabla sería otra.

![Escalamiento](fig/fig3_scaling_final.png)

**Figura 3.** Resultado final (punto = semilla, raya = mediana).

## 4. Estudio de hiperparámetros (GA desde cero)

Población {20, 50, 100, 200} × σ de mutación {0,01; 0,03; 0,1; 0,3}, 5 semillas por punto, en Rastrigin-10 y Rosenbrock-10 (160 corridas).

![Heatmap](fig/fig4_hyper_ga_heatmap.png)

**Figura 4.** Mediana de f(x) por celda.

**Tabla 4.** Varianza de log₁₀ f explicada por cada factor (ANOVA de dos vías).

| | Población | σ | Interacción | Ruido entre semillas |
|---|---|---|---|---|
| Rastrigin-10 | **41 %** | 18 % | 26 % | 15 % |
| Rosenbrock-10 | 21 % | 9 % | 6 % | **64 %** |

**Qué importó.** En Rastrigin, la población con 20 individuos y σ ≥ 0,03 la mediana es ~10⁻⁴, contra 2,25 con el valor por defecto (100; 0,1). Hay interacción: σ = 0,01 es lo peor con población chica (23,9) y lo mejor con grande (2,0). Una población chica hace más generaciones, y σ debe reponer la diversidad. **Qué no importó.** En Rosenbrock, nada. El 64 % de la varianza es ruido entre semillas.

**El ajuste cambia la conclusión, por eso va aparte.** "GA-tuned" (20; 0,1), con las semillas del bake-off, pasa en Rastrigin-10/30 de 1,69 y 8,81 a 8·10⁻⁵ y 1,4·10⁻⁴ (segundo tras el ABC), pero en Rosenbrock-30 empeora (39,9 contra 29,8): no se transfiere.

## 5. Control de estructura y enunciado de No Free Lunch

El ABC "resolvió" Rastrigin en toda dimensión. Para entender por qué, repetimos el protocolo con Rastrigin desplazado y desplazado + rotado (no separable) que se hicieron 480 corridas.

![Ablación](fig/fig5_ablation_structure.png)

**Figura 5.** Mediana final, 20 semillas.

Desplazar no cambia nada (el ABC sigue en 0), no es sesgo al centro. En cambio, Rotar destruye su ventaja en d = 10 pasa de 0 a 24,6, peor que GA (8,6), PSO (12,4) y HC (16,4); en d = 30, a 203, peor que todos menos RS. Su movimiento cambia una coordenada, y en una función separable eso es resolver d problemas de 1 dimensión. GA y PSO empeoran ~3 veces.

**No Free Lunch, en nuestros datos:**
- **Separable y multimodal (Rastrigin).** Gana el movimiento de una coordenada con población (ABC). La trayectoria única (SA) queda atrapada.
- **Multimodal y no separable (Rastrigin rotado).** Gana el GA, cuyo cruce BLX mueve todas las coordenadas a la vez; el ABC cae al cuarto lugar en d = 10 y al quinto en d = 30.
- **Valle curvo, casi unimodal (Rosenbrock).** Gana lo que achica su paso solo: HC (σ adaptativo) empata en d = 10 y el ABC (paso = diferencia entre fuentes que convergen) gana en d = 30. Su acoplamiento es solo entre coordenadas vecinas; no lo probamos rotando. GA y PSO, de paso fijo, se quedan en ~20–30.
- **Discreto con estructura local de aristas (TSP).** Gana lo que explota información del problema; NN+2opt hasta n = 30 y el ACO, que usa la visibilidad 1/d más la memoria de aristas, en n = 50.

Ningún algoritmo gana en todo.

## 6. Brazo LLM: opción A (FunSearch)

**Por qué A.** Es la única que produce un artefacto legible, y aplica el patrón generador poco confiable + evaluador sólido de la semana 9.

**Diseño.** Un esqueleto fijo va de i a la no visitada j con mayor `priority(i, j, unvisited, D, start)`: cualquier `priority` da un tour válido. El LLM (`qwen2.5:3b` en Ollama, T = 0,8) recibe los dos mejores programas con su puntaje y escribe `priority_v2`. El evaluador corre el código en un proceso aparte (AST filtrado, builtins recortados, timeout de 30 s) y puntúa largo / largo-NN en 8 instancias de 30 ciudades. GA-params busca 4 pesos de una prioridad fija sobre d(i,j), d(j,start), d(j,start)·progreso y la media y el mínimo de d(j, no visitadas). Ambos parten de NN. La prueba usa 30 instancias nuevas (n = 20, 30, 50).

**Qué es "presupuesto igual".** 1 unidad = 1 llamada al evaluador = puntuar una heurística candidata. Cada brazo recibe B = 50 por corrida, y cada muestra del LLM gasta su unidad aunque falle o repita un programa. Lo defendemos así: el evaluador cuesta lo mismo por candidato, cobrar las fallas evita premiar a un generador que acierta 1 de cada 10, y contar tokens como evaluaciones mezclaría unidades (van aparte). Esta definición favorece al LLM, en una corrida suya (~105 s) el GA alcanzaría para ~2 500 evaluaciones en la misma laptop. Por eso agregamos B = 500.

![FunSearch vs GA](fig/fig6_llm_vs_ga_params.png)

**Figura 6.** Mejor puntaje por llamada al evaluador y destino de las muestras.

**Resultados.**
- **GA-params:** 0,914 ± 0,007 en entrenamiento; las 10 semillas mejoran a NN. Con B = 500, 0,900.
- **FunSearch:** solo 1 de 5 corridas supera a NN (0,952, en la muestra 37). Las otras 4 devuelven la semilla NN.
- **Fallas (reportadas, no descartadas).** 48/245 (20 %): 29 de ejecución (formas de arreglos numpy, `min()` vacío en la última ciudad, nombres sin definir), 15 salidas inválidas (NaN/inf o un arreglo) y 4 de sintaxis; ninguna rechazada por el sandbox ni por timeout. De las 197 que corren, 137 son peores que NN, 57 empatan y 3 mejoran; 30 son copias exactas.
- **Prueba (Fig. 7):** GA-params 0,917 (B = 50) y 0,904 (B = 500); mejor FunSearch 0,967; NN+2opt de referencia 0,87.
- **Costo:** 119 769 tokens (mediana 408 de entrada / 73 de salida por llamada) y 526 s, contra 0 tokens y 3 s del GA.

![Prueba](fig/fig7_llm_test_generalization.png)

**Figura 7.** Largo / NN en prueba.

**Interpretabilidad.** La heurística ganadora es una línea: `-D[i,j] + max(D[i,unvisited] + D[j,unvisited], key=…)`. El `key` es código muerto que equivale a −d(i,j) + máx_u [d(i,u) + d(j,u)]. Entre candidatas cercanas premia a la que queda lejos de alguna no visitada, visita primero las ciudades periféricas para no dejarlas como desvíos caros al final. El docstring dice otra cosa ("la segunda ciudad más cercana"), la explicación sale del código, no del modelo. Es la misma idea que el GA encontró con números: su peso sobre la distancia media a las no visitadas converge a un bono de 0,58 ± 0,27. La diferencia es la constante. Con 0,5 en vez de 1 (chequeo a posteriori, fuera de presupuesto), la idea del LLM da 0,931 en entrenamiento y 0,925 en prueba, cerca del GA. La legibilidad permitió entender qué aprendieron ambos, pero 4 pesos con nombre también se leen, y el modelo de 3B no ganó en ningún otro eje.

## 7. Dónde pudimos ser injustos

- **Definición de presupuesto.** Ignora el costo por evaluación: el ACO gasta 10–20 veces el tiempo de NN+2opt, y su visibilidad 1/d no paga presupuesto. Al revés, cobrarle al 2-opt una evaluación completa por movimiento lo perjudica (con evaluación delta haría ~n/4 veces más), y aun así ganó en TSP-30. El tope también decide el orden (§3).
- **Ajuste desigual.** Solo el GA tuvo grilla (vale hasta 4 órdenes de magnitud), así que la tabla usa valores por defecto. El SA tuvo un piloto de 3 semillas (0–2, no reusadas) y el ABC usa `limit` = n_fuentes·d (Karaboga). PSO y ACO quizá mejorarían con grilla.
- **Líneas base.** HC y NN+2opt no se ajustaron; con una instancia por tamaño, la victoria de NN+2opt en n = 30 puede ser propia de ella.
- **Un error corregido después de ver los datos.** Fijamos éxito en Rastrigin como f < 1 porque "el mínimo local más bajo vale 0,995", pero 0,995 < 1 y el umbral premiaba quedar atrapado. Ahora es f < 0,5; el SA en Rastrigin-2 baja de 65 % a 20 % de éxito.
- **Brazo LLM.** 3B y 50 muestras es mínimo frente a FunSearch real; con `qwen2.5:7b` o más muestras podría cambiar, y no lo sabemos sin correrlo. Las 4 features de GA-params las elegimos nosotros del conocimiento que el LLM tuvo que descubrir solo. Usamos un único prompt sin ajustar.

## 8. ¿Las metáforas biológicas se ganaron su lugar?

No. En el mismo TSP las hormigas les ganan a las abejas (0,23 % contra 0,37 % en n = 30; 0,74 % contra 2,97 % en n = 50), y en Rastrigin las abejas les ganan a todos. Ambas victorias se explican por la memoria y el movimiento. El ACO guarda una matriz n × n de aristas y la combina con 1/d: es construcción greedy aleatorizada con memoria, y va adelante desde la evaluación 1, antes de que exista feromona (Fig. 2). El ABC para TSP guarda 20 tours y los perturba con contadores de abandono que tiene búsqueda local paralela con reinicios, y rinde como el SA, no como el ACO. En continuo, su ventaja era moverse de a una coordenada; al rotar el problema, con las mismas abejas, el resultado se invierte. Renombrados como "construcción con memoria de aristas" y "búsqueda por coordenadas con reinicios", la tabla diría lo mismo. La metáfora sirve para enseñar, no para explicar.


