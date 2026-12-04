# Planificación logística: enfoques clásico, con LLM e híbrido

Nicolás Naranjo · Andres Vega · Diego Changotasig

## Problema y motivación

El problema consiste en entregar paquetes desde sus orígenes hasta sus destinos mediante camiones que circulan por una red de rutas. Una solución es una secuencia de acciones de carga, desplazamiento y descarga. Un simulador comprueba las precondiciones de cada acción, la capacidad y la meta final sin consultar al modelo de lenguaje. Esto permite comparar la búsqueda explícita de planes con la generación directa de texto.

## Enfoque clásico

La implementación oficial usa búsqueda en anchura (BFS) sobre un problema PDDL. `pyperplan` lee e instancia el problema y `code/classical_pddl.py` realiza la búsqueda. Como todas las acciones cuestan un paso, BFS encuentra un plan con el mínimo número de acciones si termina y si el modelo PDDL representa correctamente el problema original. El límite de 120 segundos incluye la instanciación: alcanzar ese límite no demuestra que no exista solución. Los planes se contrastan además con el simulador de la instancia JSON. En 100 instancias, un segundo BFS sobre JSON obtuvo las mismas longitudes óptimas (`results/crosscheck-optimal.json`).

## Enfoque con LLM

Se usa `qwen2.5:3b` mediante Ollama para producir directamente un plan en JSON. El prompt describe las ubicaciones, las rutas, los camiones, los paquetes, la capacidad, las precondiciones y la meta. El modelo devuelve una secuencia de acciones `load`, `drive` y `unload`; la comprobación de legalidad y de la meta corresponde al verificador independiente. La implementación registra la solicitud, la respuesta, la semilla, la configuración, los tiempos y los errores. El identificador de modelo suministrado se registra, pero no se comprueba automáticamente contra el servidor.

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

**Dónde se cortó el trabajo.** El enfoque directo mostró que el LLM no puede seguir el estado del mundo a lo largo de un plan: en 220 de 299 fallos cargó un paquete donde el camión no estaba. La búsqueda, en cambio, es justo lo que BFS hace con garantía. Al LLM se le deja la tarea que se parece a lo que hace bien, reescribir texto en otro formato línea por línea, y se le quita la que requiere memoria de estado. La traducción es el único punto sin garantía, así que el plan se valida contra la instancia original: BFS garantiza el óptimo del modelo que recibe, no que ese modelo sea el problema real. El revisor solo puede usar las reglas del dominio y no la instancia, para que el híbrido no dependa de la traducción correcta que hace `to_pddl.py`.

**Pruebas del prompt.** Se probaron cinco versiones en seis instancias de desarrollo de `data/direct-eval.json`, nunca en el conjunto oficial (`results/hybrid-dev-v*.jsonl`). Sin ejemplo (v1), el modelo inventó nombres y escribió metas con `not`. Con un ejemplo de una instancia inventada (v2), el formato mejoró, pero siguió negando hechos en la meta, inducido por un comentario del dominio ("fuera de todo camión"). Al quitar los comentarios (v3), el PDDL ya se podía leer, pero cada ruta aparecía en un solo sentido y el problema no tenía plan. Pedir una línea por ruta con los dos sentidos (v4) y prohibir `not` en todo el archivo (v5) llevó el resultado a 3 de 6. En estas pruebas, la reparación nunca agregó las rutas faltantes y una vez produjo un modelo con capacidad 3 en lugar de 2, resoluble pero falso, que solo el verificador detectó.

## Diseño experimental

El conjunto oficial `data/instances.json` contiene 100 instancias conectadas, 25 por nivel de dificultad: 2, 4, 6 y 7 paquetes. Cada instancia tiene cuatro ubicaciones, dos camiones y capacidad dos por camión. Se usaron las semillas 1, 2 y 3. BFS usó un límite de 120 segundos que incluye la instanciación y la búsqueda; el método directo usó un tiempo límite de socket de 120 segundos. El simulador independiente comprueba las acciones y la meta; la corrección es la fracción de planes válidos. Las semillas repiten las mismas instancias, de modo que las 300 ejecuciones no son 300 instancias independientes.

Para la ejecución directa oficial se usó `qwen2.5:3b`, ID registrado `357c53fb659c`, temperatura 0,2 y límite de 1500 tokens. El archivo `results/direct-final.jsonl` conserva las solicitudes, respuestas y tiempos. El híbrido usó el mismo modelo e ID, la misma temperatura y el mismo límite de tokens, con el prompt v5, hasta dos intentos de traducción y 120 s por llamada al BFS (`results/hybrid.jsonl`). Su ablación se reconstruye a partir de los intentos registrados, sin llamadas nuevas al LLM (`code/hybrid_ablation.py`). El conjunto anterior `data/direct-eval.json` y sus resultados fueron un piloto de desarrollo, no el experimento oficial.

## Resultados

En la ejecución oficial, BFS produjo 300/300 planes válidos. Para cada semilla, las 100/100 instancias fueron válidas: el intervalo de Wilson del 95 % es aproximadamente [96,3 %, 100 %]. En cada grupo de 25 instancias por nivel y semilla, fue 25/25, con intervalo [86,7 %, 100 %].

El método directo produjo 1/300 planes válidos: 0/100 con la semilla 1, 1/100 con la semilla 2 y 0/100 con la semilla 3. Los intervalos de Wilson del 95 % correspondientes son [0 %, 3,7 %], [0,18 %, 5,45 %] y [0 %, 3,7 %]. El único plan válido pertenece al nivel de 2 paquetes; los demás niveles tuvieron 0/25 para cada semilla, con intervalo [0 %, 13,3 %] por grupo. Véanse `results/direct-final-summary.csv` y `results/classical-pddl-summary.csv` para todos los grupos y sus intervalos.

En BFS, la mediana del tiempo por instancia fue de 0,003 s, 0,051 s, 2,50 s y 21,24 s para 2, 4, 6 y 7 paquetes, respectivamente. Para el nivel 7, la media fue 20,58 s con intervalo de confianza del 95 % [19,60 s, 21,48 s]. La tabla completa de escalado y sus intervalos está en `results/classical-pddl-scaling.csv`. Estos tiempos dependen del equipo y las condiciones de ejecución.

El piloto anterior del método directo obtuvo 8 planes válidos en 300 ejecuciones. Usó otro conjunto y un límite de 900 tokens, por lo que no debe mezclarse con el resultado oficial. Sus datos están en `results/direct-summary.csv`.

El híbrido produjo 152/300 planes válidos y ningún plan inválido entregado. Por semilla fueron 35/100 [26,4 %, 44,7 %], 57/100 [47,2 %, 66,3 %] y 60/100 [50,2 %, 69,1 %] (Wilson 95 %). Por nivel, la media por instancia fue 78,7 % [65,3, 89,3], 48,0 % [34,7, 62,7], 40,0 % [26,7, 53,3] y 36,0 % [22,7, 49,3] para 2, 4, 6 y 7 paquetes (bootstrap 95 %). A diferencia del método directo, cae de forma gradual y no se queda en el piso. 146 de los 152 planes tienen el largo óptimo; los otros 6 son a lo sumo un 10 % más largos. El tiempo de extremo a extremo tuvo una mediana de 6,5 s y un percentil 95 de 43,7 s, que incluye el BFS sobre el PDDL generado. Detalles en `results/hybrid-summary.csv` y `results/hybrid-analysis/`.

La diferencia entre semillas es mayor que la que explican los intervalos. En 38 de las 100 primeras traducciones con la semilla 1, el modelo declaró un nivel de carga de más (capacidad 3), frente a 12 con cada una de las otras semillas. Entre las semillas 2 y 3, el primer PDDL fue idéntico en 48 instancias. El resultado del híbrido depende del muestreo del LLM, no solo de la instancia.

### Ablación del híbrido

Cada variante se reconstruye a partir de los intentos registrados: hace las mismas llamadas que el híbrido completo hasta el punto en que se separa de él (`results/hybrid-analysis/ablation.csv`, [figura](fig/06-hybrid-ablation.png)).

| Variante (300 ejecuciones) | Válidos | Entregados pero inválidos |
|---|---|---|
| Híbrido completo | 152 (50,7 % [43,0, 58,0]) | 0 |
| Sin reparación | 137 (45,7 %) | 0 |
| Sin verificador | 150 (50,0 %) | 85 (28,3 % [22,0, 35,0]) |
| Sin BFS (= LLM directo) | 1 (0,3 %) | 297 (99,0 %) |

BFS es el componente que más aporta: +50,3 puntos [43,0, 57,7]. La reparación suma +5,0 puntos [2,7, 7,7]: de 160 reintentos, solo 15 terminaron en un plan aceptado, 13 de ellos tras un "sin plan" y 2 tras un plan rechazado; 50 reintentos repitieron un PDDL ilegible. **El verificador es decorativo si se mide solo la validez** (+0,7 puntos [0, 2,0]), pero sin él el híbrido habría entregado 85 planes incorrectos sin ningún aviso: el 9 % de las ejecuciones con 2 paquetes y el 41 % con 6. Su valor no está en resolver más instancias, sino en convertir respuestas incorrectas en abstenciones detectables.

### Scorecard

| Eje | Clásico | LLM directo | Híbrido |
|---|---|---|---|
| Corrección | 300/300 | 1/300 | 152/300 |
| Validez por semilla (Wilson 95 %) | 100/100 en cada semilla [96,3 %, 100 %] | 0/100 [0 %, 3,7 %]; 1/100 [0,18 %, 5,45 %]; 0/100 [0 %, 3,7 %] | 35/100 [26,4 %, 44,7 %]; 57/100 [47,2 %, 66,3 %]; 60/100 [50,2 %, 69,1 %] |
| Garantía | Plan óptimo si termina, respecto al modelo PDDL | Ninguna | Si entrega un plan, es válido (verificado); óptimo solo si la traducción es fiel. No garantiza responder |
| Calidad | Óptimo por construcción | Un solo plan válido | 146/152 óptimos; máximo 1,10 × el óptimo |
| Costo | Estados expandidos: mediana 3,2 M en el nivel 7 | Tokens de salida: mediana 412 en el nivel 7 | Mediana de 2 493 tokens de entrada y 417 de salida, más el BFS |
| Latencia (mediana / p95) | Nivel 7: 21,2 s / 23,7 s | Mediana 11,4 s en el nivel 7 | Total 6,5 s / 43,7 s; nivel 7: 14,7 s / 109,5 s |
| Reproducibilidad | Mismo plan en las 3 semillas | — | Primer PDDL distinto en las 3 semillas para 45 de 100 instancias; resultado final igual en las 3 para 38 |
| Escalado | Correcto en todo nivel; tiempo ≈ × 8 por paquete adicional en los niveles altos (2,5 s → 21,2 s de 6 a 7 paquetes) | En el piso desde el nivel 2 | 79 % → 48 % → 40 % → 36 % |
| Interpretabilidad | Plan + certificado de optimalidad | Solo el plan | PDDL legible + plan + veredicto del verificador |
| Modo de fallo | Tiempo agotado (no observado) | Equivocado con confianza: entrega 297 planes inválidos; 2 respuestas truncadas | Se abstiene: PDDL ilegible (72), plan rechazado (68), sin plan (5), tiempo agotado (3) |

Las mismas 100 instancias se repiten en cada semilla. Los intervalos de Wilson se calculan por semilla, no sobre 300 instancias independientes.

La [validez por nivel](fig/01-validity.png) y la [diferencia pareada](fig/02-paired-difference.png) utilizan intervalos bootstrap del 95 % por instancia. Al observar solo ceros o solo unos, el intervalo bootstrap tiene anchura cero; esto no implica certeza. El Scorecard calculado está en `results/official-comparison-v2/`. Las otras figuras muestran las [categorías de fallo](fig/03-direct-failures.png), los [tiempos individuales](fig/04-timing.png) y la [longitud relativa de los planes válidos](fig/05-plan-length.png). La figura de calidad incluye una sola ejecución válida del método directo. Los tiempos miden trabajos distintos y no se deben comparar directamente.

## Análisis de fallos

El verificador registra solo el primer fallo por ejecución. En la ejecución directa oficial, 220 de las 299 ejecuciones inválidas fallaron primero al intentar cargar cuando el camión no estaba en la ubicación indicada. Dos respuestas alcanzaron el límite de salida y se clasificaron como truncadas. Las categorías por nivel y semilla están en `results/direct-final-summary.csv`.

BFS no tuvo fallos en estas 300 ejecuciones. Esto no establece que esté libre de fallos en otras instancias ni que el modelo PDDL siempre corresponda al problema original.

**Híbrido.** Los 148 fallos son abstenciones detectables ([figura](fig/07-hybrid-failures.png), `results/hybrid-analysis/failures.csv`):

| Fallo final | Ejecuciones | Categoría del Duel | Quién lo detecta |
|---|---|---|---|
| PDDL ilegible (`parse_error`) | 72 | malformado → detectado | lector de pyperplan |
| Plan rechazado (`invalid_plan`) | 68 | modelo equivocado → detectado | verificador sobre la instancia original |
| Problema sin plan (`no_plan`) | 5 | modelo equivocado → detectado | BFS, por agotamiento |
| BFS sin terminar (`solver_timeout`) | 3 | tiempo agotado | límite de 120 s |

Al comparar cada PDDL con el de referencia (solo para el análisis, [figura](fig/08-translation-errors.png)), solo 105 de las 300 primeras traducciones fueron exactas: 50 de 75 con 2 paquetes y 15 de 75 con 7. Los errores más frecuentes fueron rutas en un solo sentido, un nivel de carga de más, hechos `pkg-at` de más en el estado inicial, camiones sin posición inicial y metas incompletas.

**Fallos silenciosos.** Hay dos que el híbrido no puede detectar por sí mismo:
1. **Un modelo más permisivo que la realidad**, por ejemplo con capacidad 3 o una ruta inventada. Produce planes que BFS encuentra sin problema y que solo rechaza el verificador. Sin él habrían sido 85 respuestas incorrectas (28 %).
2. **Un modelo distinto que, por casualidad, da un plan válido.** 37 de los 152 planes aceptados salieron de traducciones que no coinciden con la referencia, por ejemplo con una ruta de menos que el plan no usaba. Esos planes son válidos, pero su optimalidad ya no está garantizada: 6 de los 152 son más largos que el óptimo, y nada en el pipeline lo indica.

El revisor de invariantes no puede ver errores coherentes, como un nivel de más con su cadena `next` completa. Además, pyperplan acepta sin aviso predicados que no están en el dominio.

## Aspectos en los que pudimos ser injustos

Los resultados dependen de la distribución de instancias, del modelo, del prompt y de los parámetros elegidos. El método directo no recibió una oportunidad de reparación tras la verificación, y el híbrido sí. Además, el híbrido recibió un prompt más trabajado: cinco versiones, con un ejemplo resuelto de una instancia inventada, frente a un prompt directo sin ejemplos. El verificador del híbrido usa la instancia JSON original. En nuestro banco, esa instancia existe y `to_pddl.py` la traduce sin errores: el clásico es, en efecto, un híbrido con un traductor perfecto. El híbrido mide qué pasaría si la entrada solo estuviera en lenguaje natural, pero nuestras descripciones son frases generadas a partir del JSON, mucho más regulares que un texto real. El híbrido se ejecutó en otro equipo que el directo y el clásico, así que sus tiempos no se comparan directamente con los de esos dos enfoques. Los intervalos por semilla describen la incertidumbre por instancia bajo sus supuestos y no garantizan representatividad para otros problemas. El tiempo depende del equipo y su carga. Los resultados del piloto no son comparables directamente con los oficiales.

## Recomendación para el despliegue

Pendiente: comparar los tres enfoques y la ablación antes de formular una recomendación, sus condiciones de supervisión y la evidencia que podría cambiarla.

## Qué haríamos con tres meses más

Pendiente.
