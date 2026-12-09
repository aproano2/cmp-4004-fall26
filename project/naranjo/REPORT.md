# Planificación logística: enfoques clásico, con LLM e híbrido

Nicolás Naranjo · Andres Vega · Diego Changotasig

## Problema y motivación

El problema consiste en entregar paquetes desde sus orígenes hasta sus destinos mediante camiones que circulan por una red de rutas. Una solución es una secuencia de acciones de carga, desplazamiento y descarga. Un simulador comprueba las precondiciones de cada acción, la capacidad y la meta final sin consultar al modelo de lenguaje. Esto permite comparar la búsqueda explícita de planes con la generación directa de texto.

## Enfoque clásico

La implementación oficial usa búsqueda en anchura (BFS) sobre un problema PDDL. `pyperplan` lee e instancia el problema y `code/classical_pddl.py` realiza la búsqueda. Como todas las acciones cuestan un paso, BFS encuentra un plan con el mínimo número de acciones si termina y si el modelo PDDL representa correctamente el problema original. El límite de 120 segundos incluye la instanciación: alcanzar ese límite no demuestra que no exista solución. Los planes se contrastan además con el simulador de la instancia JSON. En 100 instancias, un segundo BFS sobre JSON obtuvo las mismas longitudes óptimas (`results/crosscheck-optimal.json`).

## Enfoque con LLM

Se usa `qwen2.5:3b`, un modelo de aproximadamente 3 mil millones de parámetros, ejecutado localmente mediante Ollama en CPU, para producir directamente un plan en JSON. El prompt describe las ubicaciones, las rutas, los camiones, los paquetes, la capacidad, las precondiciones y la meta. El modelo devuelve una secuencia de acciones `load`, `drive` y `unload`; la comprobación de legalidad y de la meta corresponde al verificador independiente. La implementación registra la solicitud, la respuesta, la semilla, la configuración, los tiempos y los errores. El identificador de modelo suministrado se registra, pero no se comprueba automáticamente contra el servidor.

Durante el desarrollo se probaron cuatro versiones del prompt. En el primer ejemplo, la versión inicial movió un camión antes de cargar; la segunda produjo seis acciones válidas según revisión manual. En una instancia con dos paquetes y capacidad 1, la segunda versión omitió el segundo paquete y la tercera intentó cargarlo desde una ubicación distinta de la del camión. Una cuarta versión pidió un borrador de razonamiento, pero repitió el segundo fallo. Se conservó la tercera versión por ser más simple; sus solicitudes y respuestas se encuentran en `results/`. Estos casos son pruebas de desarrollo y no sustituyen la evaluación independiente.

## Arquitectura híbrida

```
 hechos de la instancia ──► [LLM qwen2.5:3b] ──► problema PDDL ──► [BFS propio] ──► plan
 (mismo texto que el           traduce, no                         óptimo para        │
  enfoque directo)             planifica                           ese modelo         ▼
        ▲                                                                   [verificador sobre
        │          error de lectura / "sin plan" / plan rechazado            la instancia JSON]
        └──────── + hallazgos del revisor de invariantes (lint) ◄─────────── rechaza │ acepta
                   máximo 2 intentos; si no, el híbrido no responde                  ▼
                                                                               plan entregado
```

`code/hybrid.py` divide el trabajo en cuatro componentes. El **LLM** recibe los mismos hechos que el enfoque directo y escribe solo el problema PDDL; el dominio `data/pddl/domain.pddl` es fijo. **BFS** (`solve()` de `code/classical_pddl.py`) resuelve ese PDDL. El **verificador** (`evaluate_plan`) simula el plan sobre la instancia original. La **reparación** devuelve al LLM el error (PDDL ilegible, problema sin plan o plan rechazado) junto con lo que detecta un revisor de invariantes del dominio (`lint()` en `code/translation_diff.py`): rutas declaradas en un solo sentido, cadena de niveles incoherente o un camión sin posición inicial. El revisor usa solo el PDDL escrito por el LLM, nunca la respuesta correcta. Se permiten dos intentos en total; si ninguno da un plan verificado, el híbrido no responde.

**Dónde se cortó el trabajo.** En el método directo, 220 de 299 ejecuciones inválidas fallaron primero al intentar cargar un paquete donde el camión no estaba. El híbrido asigna la búsqueda a BFS y pide al LLM traducir los hechos a PDDL. El plan se valida contra la instancia original: BFS garantiza el óptimo del modelo que recibe si termina, no que ese modelo sea fiel al problema real. El revisor solo usa las reglas del dominio y no la instancia, para que el híbrido no dependa de la traducción correcta que hace `to_pddl.py`.

**Pruebas del prompt.** Se probaron cinco versiones en seis instancias de desarrollo de `data/direct-eval.json`, nunca en el conjunto oficial (`results/hybrid-dev-v*.jsonl`). Sin ejemplo (v1), el modelo inventó nombres y escribió metas con `not`. Con un ejemplo de una instancia inventada (v2), el formato mejoró, pero siguió negando hechos en la meta, inducido por un comentario del dominio ("fuera de todo camión"). Al quitar los comentarios (v3), el PDDL ya se podía leer, pero cada ruta aparecía en un solo sentido y el problema no tenía plan. Pedir una línea por ruta con los dos sentidos (v4) y prohibir `not` en todo el archivo (v5) llevó el resultado a 3 de 6. En estas pruebas, la reparación nunca agregó las rutas faltantes y una vez produjo un modelo con capacidad 3 en lugar de 2, resoluble pero falso, que solo el verificador detectó.

## Diseño experimental

El conjunto oficial `data/instances.json` contiene 100 instancias conectadas, 25 por nivel de dificultad: 2, 4, 6 y 7 paquetes. Cada instancia tiene cuatro ubicaciones, dos camiones y capacidad dos por camión. Se usaron las semillas 1, 2 y 3. BFS usó un límite de 120 segundos que incluye la instanciación y la búsqueda; el método directo usó un tiempo límite de socket de 120 segundos. El simulador independiente comprueba las acciones y la meta; la corrección es la fracción de planes válidos. Las semillas repiten las mismas instancias, de modo que las 300 ejecuciones no son 300 instancias independientes.

Para la ejecución directa oficial se usó `qwen2.5:3b`, ID registrado `357c53fb659c`, temperatura 0,2 y límite de 1500 tokens. El archivo `results/direct-final.jsonl` conserva las solicitudes, respuestas y tiempos. El híbrido usó el mismo modelo e ID, la misma temperatura y el mismo límite de tokens, con el prompt v5, hasta dos intentos de traducción y 120 s por llamada al BFS (`results/hybrid.jsonl`). Su ablación se reconstruye a partir de los intentos registrados, sin llamadas nuevas al LLM (`code/hybrid_ablation.py`). El conjunto anterior `data/direct-eval.json` y sus resultados fueron un piloto de desarrollo, no el experimento oficial.

## Resultados

En la ejecución oficial, BFS produjo 300/300 planes válidos. Para cada semilla, las 100/100 instancias fueron válidas: el intervalo de Wilson del 95 % es aproximadamente [96,3 %, 100 %]. En cada grupo de 25 instancias por nivel y semilla, fue 25/25, con intervalo [86,7 %, 100 %].

El método directo produjo 1/300 planes válidos: 0/100 con la semilla 1, 1/100 con la semilla 2 y 0/100 con la semilla 3. Los intervalos de Wilson del 95 % correspondientes son [0 %, 3,7 %], [0,18 %, 5,45 %] y [0 %, 3,7 %]. El único plan válido pertenece al nivel de 2 paquetes; los demás niveles tuvieron 0/25 para cada semilla, con intervalo [0 %, 13,3 %] por grupo. Véanse `results/direct-final-summary.csv` y `results/classical-pddl-summary.csv` para todos los grupos y sus intervalos.

En BFS, la mediana del tiempo por instancia fue de 0,003 s, 0,051 s, 2,50 s y 21,24 s para 2, 4, 6 y 7 paquetes, respectivamente. Para el nivel 7, la media fue 20,58 s con intervalo de confianza del 95 % [19,60 s, 21,48 s]. La tabla completa de escalado y sus intervalos está en `results/classical-pddl-scaling.csv`. Estos tiempos dependen del equipo y las condiciones de ejecución.

El piloto anterior del método directo obtuvo 8 planes válidos en 300 ejecuciones. Usó otro conjunto y un límite de 900 tokens, por lo que no debe mezclarse con el resultado oficial. Sus datos están en `results/direct-summary.csv`.

El híbrido produjo 152/300 planes válidos y ningún plan inválido entregado. Por semilla fueron 35/100 [26,4 %, 44,7 %], 57/100 [47,2 %, 66,3 %] y 60/100 [50,2 %, 69,1 %] (Wilson 95 %). Por nivel, la media por instancia fue 78,7 % [65,3, 89,3], 48,0 % [34,7, 62,7], 40,0 % [26,7, 53,3] y 36,0 % [22,7, 49,3] para 2, 4, 6 y 7 paquetes (bootstrap 95 %). Los intervalos se solapan. Entre los 152 planes válidos, 146 fueron óptimos: 96,05 % [91,39 %, 99,37 %]. La razón media de longitud respecto al óptimo fue 1,00257 [1,00053, 1,00546]. Estas medidas son condicionales a entregar un plan válido; el máximo observado, 1,095, no es una cota para otras instancias. La mediana del tiempo de extremo a extremo fue 6,48 s [5,80, 7,29] y el percentil 95 observado fue 43,7 s, incluido BFS sobre el PDDL generado. Detalles en `results/hybrid-summary.csv` y `results/hybrid-analysis/`.

En 38 de las 100 primeras traducciones con la semilla 1, el modelo declaró un nivel de carga de más (capacidad 3), frente a 12 con cada una de las otras semillas. Entre las semillas 2 y 3, el primer PDDL fue idéntico en 48 instancias. Se observaron diferencias por semilla en la traducción y en la validez, pero este análisis no establece que una cause la otra ni incluye una prueba pareada de esa asociación.

### Ablación del híbrido

Las variantes sin reparación y sin verificador se reconstruyen a partir de los intentos registrados (`results/hybrid-analysis/ablation.csv`, [figura](fig/hybrid-analysis-v2/06-hybrid-ablation.png)). La fila «LLM directo» es una comparación entre sistemas, no una ablación que quite solo BFS: también cambian el prompt, la representación de salida y la reparación. Los intervalos son bootstrap del 95 % por instancia, agrupando sus tres semillas.

| Variante (300 ejecuciones) | Válidos | Entregados pero inválidos |
|---|---|---|
| Híbrido completo | 152 (50,7 % [43,0, 58,0]) | 0 |
| Sin reparación | 137 (45,7 % [38,0, 53,0]) | 0 |
| Sin verificador | 150 (50,0 % [42,7, 57,3]) | 85 (28,3 % [22,0, 35,0]) |
| LLM directo | 1 (0,3 % [0,0, 1,0]) | 297 (99,0 % [97,7, 100,0]) |

La diferencia de validez entre el híbrido y el directo es +50,3 puntos [43,0, 57,7], pero no permite atribuir ese efecto solo a BFS. La diferencia con la variante sin reparación es +5,0 puntos [2,7, 7,7]: de 160 reintentos, 15 terminaron en un plan aceptado, 13 tras un «sin plan» y 2 tras un plan rechazado; 50 repitieron un PDDL ilegible. La diferencia con la variante sin verificador es +0,7 puntos [0, 2,0], pero sin verificador se habrían entregado 85 planes incorrectos: el 9 % de las ejecuciones con 2 paquetes y el 41 % con 6. El verificador convierte esos errores en abstenciones detectables.

### Scorecard

| Eje | Clásico | LLM directo | Híbrido | Evidencia |
|---|---|---|---|---|
| Corrección | 300/300 | 1/300 | 152/300 | `results/official-three-arm-v2/scorecard.csv` |
| Validez por semilla (Wilson 95 %) | 100/100 en cada semilla [96,3 %, 100 %] | 0/100 [0 %, 3,7 %]; 1/100 [0,18 %, 5,45 %]; 0/100 [0 %, 3,7 %] | 35/100 [26,4 %, 44,7 %]; 57/100 [47,2 %, 66,3 %]; 60/100 [50,2 %, 69,1 %] | `results/classical-pddl-summary.csv`, `results/direct-final-summary.csv`, `results/hybrid-summary.csv` |
| Garantía | Plan óptimo si termina, respecto al modelo PDDL | Ninguna | Si entrega un plan, es válido (verificado); óptimo solo si la traducción es fiel. No garantiza responder | `code/classical_pddl.py`, `code/hybrid.py`, `code/evaluate_direct.py` |
| Calidad | Óptimo por construcción | Un solo plan válido | Entre planes aceptados: 96,05 % óptimos [91,39, 99,37] | `results/crosscheck-optimal.json`, `results/hybrid-analysis/summary.json`, `fig/official-three-arm-v2/05-plan-length.png` |
| Costo | Nivel 7: mediana 3,217 M estados expandidos [3,152, 3,310] | Nivel 7: mediana 412 tokens de salida [384, 423] | Mediana 2 493 tokens de entrada [1 199, 2 626] y 417 de salida [324, 521], más BFS | `results/classical-pddl-evaluated.jsonl`, `results/direct-final-evaluated.jsonl`, `results/hybrid-analysis/cost.csv`, `code/bootstrap_intervals.py` |
| Latencia (mediana / p95 observado) | Nivel 7: 21,2 s / 23,7 s | Nivel 7: mediana 11,41 s [10,84, 11,98] | Total 6,48 s [5,80, 7,29] / 43,7 s; nivel 7: 14,70 s [8,69, 37,87] / 109,5 s | `results/classical-pddl-scaling.csv`, `results/direct-final-evaluated.jsonl`, `results/hybrid-analysis/cost.csv`, `code/bootstrap_intervals.py` |
| Reproducibilidad | Las 100 instancias produjeron el mismo plan en las 3 semillas | 90 instancias produjeron 3 planes distintos, 9 produjeron 2 y solo 1 produjo el mismo plan en las 3 semillas | Primer PDDL distinto en las 3 semillas para 45 de 100 instancias; estado final igual en las 3 para 38 | `results/classical-pddl-evaluated.jsonl`, `results/direct-final-evaluated.jsonl`, `results/hybrid-analysis/summary.json` |
| Escalado | Correcto en todo nivel; las medianas de tiempo fueron 2,5 s y 21,2 s para 6 y 7 paquetes | Sin planes válidos desde el nivel de 4 paquetes | 78,7 % [65,3, 89,3] → 48,0 % [34,7, 62,7] → 40,0 % [26,7, 53,3] → 36,0 % [22,7, 49,3] | `fig/official-three-arm-v2/01-validity.png`, `fig/official-three-arm-v2/04-timing.png`, `results/classical-pddl-scaling.csv` |
| Interpretabilidad | Plan y garantía condicional de BFS | Solo el plan | PDDL legible + plan + veredicto del verificador | `code/classical_pddl.py`, `code/direct.py`, `code/hybrid.py` |
| Modo de fallo | Tiempo agotado (no observado) | Equivocado con confianza: entrega 297 planes inválidos; 2 respuestas truncadas | Se abstiene: PDDL ilegible (72), plan rechazado (68), sin plan (5), tiempo agotado (3) | `results/classical-pddl-summary.csv`, `results/direct-final-summary.csv`, `results/hybrid-analysis/failures.csv` |

Las mismas 100 instancias se repiten en cada semilla. Los intervalos de Wilson se calculan por semilla, no sobre 300 instancias independientes.

Los intervalos de calidad, costo y medianas de tiempo son bootstrap por instancia al 95 %: 5 000 réplicas, semilla 4004, muestreo de IDs de instancia con reemplazo y conservación de las tres semillas de cada instancia seleccionada (`code/bootstrap_intervals.py`). Las medianas se calculan sobre las ejecuciones agrupadas. Para calidad se incluyen solo los planes aceptados de las instancias seleccionadas, por lo que su número varía entre réplicas. Los percentiles 95 de latencia son valores observados, no intervalos de confianza. Los intervalos dependen de las semillas, modelo, prompt, equipos y distribución estudiados.

La [validez por nivel](fig/official-three-arm-v2/01-validity.png) y la [diferencia pareada](fig/official-three-arm-v2/02-paired-difference.png) comparan los tres enfoques y utilizan intervalos bootstrap del 95 % por instancia. Al observar solo ceros o solo unos, el intervalo bootstrap tiene anchura cero; esto no implica certeza. El scorecard calculado para los tres métodos está en `results/official-three-arm-v2/`. Las figuras de [tiempos](fig/official-three-arm-v2/04-timing.png) y [longitud relativa](fig/official-three-arm-v2/05-plan-length.png) también incluyen los tres enfoques; la de [fallos](fig/official-three-arm-v2/03-direct-failures.png) solo muestra el directo. La figura de calidad incluye una sola ejecución válida del método directo. Las figuras 06 a 08 muestran resultados del híbrido. Los tiempos miden trabajos distintos y no se deben comparar directamente.

## Análisis de fallos

**LLM directo.** El verificador registra solo el primer fallo por ejecución. De las 300 ejecuciones oficiales, 1 produjo un plan válido, 297 produjeron planes inválidos y 2 respuestas fueron truncadas.

| Fallo | Ejecuciones | Categoría del Duel | Quién lo detecta |
|---|---:|---|---|
| Camión ausente en el lugar de carga | 220 | Equivocado con confianza | Verificador |
| Ruta inexistente | 42 | Equivocado con confianza | Verificador |
| Paquete ausente en el lugar de carga | 19 | Equivocado con confianza | Verificador |
| Camión ausente en el lugar de descarga | 14 | Equivocado con confianza | Verificador |
| Paquete no transportado por el camión | 2 | Equivocado con confianza | Verificador |
| Respuesta truncada | 2 | Malformado → detectado | Límite de tokens de salida |
| Total de fallos | 299 | — | — |

Sin el verificador independiente, los 297 planes inválidos podrían entregarse como soluciones aparentemente correctas, constituyendo fallos silenciosos. El fallo más frecuente fue intentar cargar un paquete cuando el camión no estaba en la ubicación correspondiente. Las categorías por nivel y semilla están en `results/direct-final-summary.csv`, y los registros individuales en `results/direct-final-evaluated.jsonl`.

**Clásico.** BFS produjo 300/300 planes válidos. Aunque no se observaron fallos, se identifican las siguientes categorías potenciales:

| Fallo potencial | Ejecuciones | Categoría del Duel | Quién lo detecta |
|---|---:|---|---|
| Tiempo agotado | 0 | Tiempo agotado | Límite de 120 s |
| Problema sin plan | 0 | Sin solución encontrada | BFS, por agotamiento |
| PDDL ilegible | 0 | Malformado → detectado | Lector de pyperplan |
| Modelo PDDL incorrecto | 0 identificados | Modelo equivocado → potencialmente silencioso | Verificador y comparación independiente |

El principal riesgo de fallo silencioso es que el modelo PDDL no represente correctamente el problema original. La verificación independiente de los 300 planes y la coincidencia de las longitudes óptimas con un segundo BFS sobre JSON en las 100 instancias (`results/crosscheck-optimal.json`) aportan evidencia de la corrección del modelo, aunque no garantizan la ausencia de errores en futuras instancias.

**Híbrido.** Los 148 fallos son abstenciones detectables ([figura](fig/hybrid-analysis-v2/07-hybrid-failures.png), `results/hybrid-analysis/failures.csv`):

| Fallo final | Ejecuciones | Categoría del Duel | Quién lo detecta |
|---|---|---|---|
| PDDL ilegible (`parse_error`) | 72 | malformado → detectado | lector de pyperplan |
| Plan rechazado (`invalid_plan`) | 68 | modelo equivocado → detectado | verificador sobre la instancia original |
| Problema sin plan (`no_plan`) | 5 | modelo equivocado → detectado | BFS, por agotamiento |
| BFS sin terminar (`solver_timeout`) | 3 | tiempo agotado | límite de 120 s |

Al comparar cada PDDL con el de referencia (solo para el análisis, [figura](fig/hybrid-analysis-v2/08-translation-errors.png)), solo 105 de las 300 primeras traducciones fueron exactas: 50 de 75 con 2 paquetes y 15 de 75 con 7. Los errores más frecuentes fueron rutas en un solo sentido, un nivel de carga de más, hechos `pkg-at` de más en el estado inicial, camiones sin posición inicial y metas incompletas.

**Fallos silenciosos.** Hay dos que el híbrido no puede detectar por sí mismo:
1. **Un modelo más permisivo que la realidad**, por ejemplo con capacidad 3 o una ruta inventada. Produce planes que BFS encuentra sin problema y que solo rechaza el verificador. Sin él habrían sido 85 respuestas incorrectas (28 %).
2. **Un modelo distinto que, por casualidad, da un plan válido.** 37 de los 152 planes aceptados salieron de traducciones que no coinciden con la referencia, por ejemplo con una ruta de menos que el plan no usaba. Esos planes son válidos, pero su optimalidad ya no está garantizada: 6 de los 152 son más largos que el óptimo, y nada en el pipeline lo indica.

El revisor de invariantes no puede ver errores coherentes, como un nivel de más con su cadena `next` completa. Además, pyperplan acepta sin aviso predicados que no están en el dominio.

## Aspectos en los que pudimos ser injustos

Los resultados dependen de la distribución de instancias, del modelo, del prompt y de los parámetros elegidos. El método directo no recibió una oportunidad de reparación tras la verificación, y el híbrido sí. Además, el híbrido recibió un prompt más trabajado: cinco versiones, con un ejemplo resuelto de una instancia inventada, frente a un prompt directo sin ejemplos. El verificador del híbrido usa la instancia JSON original. En nuestro banco, esa instancia existe y `to_pddl.py` la traduce sin errores: el clásico es, en efecto, un híbrido con un traductor perfecto. El híbrido mide qué pasaría si la entrada solo estuviera en lenguaje natural, pero nuestras descripciones son frases generadas a partir del JSON, mucho más regulares que un texto real. El híbrido se ejecutó en otro equipo que el directo y el clásico, así que sus tiempos no se comparan directamente con los de esos dos enfoques. Los intervalos por semilla describen la incertidumbre por instancia bajo sus supuestos y no garantizan representatividad para otros problemas. El tiempo depende del equipo y su carga. Los resultados del piloto no son comparables directamente con los oficiales.

## Recomendación para el despliegue

Para las instancias estructuradas de este estudio recomendamos el método clásico, con verificación independiente antes de entregar cada plan. Produjo 100/100 planes válidos por semilla y tiene garantía de longitud mínima si termina y el PDDL es fiel. Su tiempo aumenta con el tamaño, por lo que se debe definir un límite operativo y derivar a revisión humana las instancias sin respuesta. El directo no es adecuado para entregar planes sin supervisión: solo 1/300 fue válido. El híbrido puede explorarse como prototipo cuando la entrada sea texto, pero no como sustituto automático: respondió con un plan válido en 152/300 y la fidelidad de su traducción no está garantizada.

**Supervisión.** Registrar la versión del modelo y del dominio, la instancia, el plan, el resultado del verificador, los tiempos, las abstenciones y sus causas. Revisar periódicamente la tasa de planes aceptados y rechazados, los tiempos y los cambios por tamaño de instancia. Mantener revisión humana de las abstenciones y de una muestra de planes aceptados; el verificador comprueba validez, no optimalidad del modelo traducido.

**Evidencia que cambiaría la recomendación.** Una evaluación independiente con textos logísticos reales, instancias mayores y el mismo equipo podría justificar el híbrido si mejora su tasa de respuesta verificada y cumple los límites operativos. Tiempos excesivos o agotamientos frecuentes del clásico también justificarían evaluar otros planificadores. Nuevos fallos de verificación o traducción, por el contrario, exigirían revisar el modelo y el proceso antes de ampliar el uso.

## Qué haríamos con tres meses más

1. **Mes 1:** reproducir los tres enfoques en el mismo equipo, registrar hardware y carga, y ampliar las pruebas de verificación y traducción con instancias reservadas.
2. **Mes 2:** evaluar textos logísticos reales y casos más grandes; comparar variantes con el mismo presupuesto y medir validez, abstenciones, calidad y latencia con intervalos por instancia.
3. **Mes 3:** probar alternativas de búsqueda y reparación, revisar errores con usuarios del dominio y hacer un piloto supervisado solo si los resultados satisfacen los límites operativos acordados.
