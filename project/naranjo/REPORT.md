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

Pendiente: documentar la implementación, su división de trabajo, el diagrama y sus resultados. La arquitectura prevista usa el LLM para generar el problema PDDL y BFS para resolverlo. El plan resultante debe validarse contra la instancia JSON original, pues resolver el PDDL generado no garantiza que la traducción sea fiel.

## Diseño experimental

El conjunto oficial `data/instances.json` contiene 100 instancias conectadas, 25 por nivel de dificultad: 2, 4, 6 y 7 paquetes. Cada instancia tiene cuatro ubicaciones, dos camiones y capacidad dos por camión. Se usaron las semillas 1, 2 y 3. BFS usó un límite de 120 segundos que incluye la instanciación y la búsqueda; el método directo usó un tiempo límite de socket de 120 segundos. El simulador independiente comprueba las acciones y la meta; la corrección es la fracción de planes válidos. Las semillas repiten las mismas instancias, de modo que las 300 ejecuciones no son 300 instancias independientes.

Para la ejecución directa oficial se usó `qwen2.5:3b`, ID registrado `357c53fb659c`, temperatura 0,2 y límite de 1500 tokens. El archivo `results/direct-final.jsonl` conserva las solicitudes, respuestas y tiempos. El conjunto anterior `data/direct-eval.json` y sus resultados fueron un piloto de desarrollo, no el experimento oficial.

## Resultados

En la ejecución oficial, BFS produjo 300/300 planes válidos. Para cada semilla, las 100/100 instancias fueron válidas: el intervalo de Wilson del 95 % es aproximadamente [96,3 %, 100 %]. En cada grupo de 25 instancias por nivel y semilla, fue 25/25, con intervalo [86,7 %, 100 %].

El método directo produjo 1/300 planes válidos: 0/100 con la semilla 1, 1/100 con la semilla 2 y 0/100 con la semilla 3. Los intervalos de Wilson del 95 % correspondientes son [0 %, 3,7 %], [0,18 %, 5,45 %] y [0 %, 3,7 %]. El único plan válido pertenece al nivel de 2 paquetes; los demás niveles tuvieron 0/25 para cada semilla, con intervalo [0 %, 13,3 %] por grupo. Véanse `results/direct-final-summary.csv` y `results/classical-pddl-summary.csv` para todos los grupos y sus intervalos.

En BFS, la mediana del tiempo por instancia fue de 0,003 s, 0,051 s, 2,50 s y 21,24 s para 2, 4, 6 y 7 paquetes, respectivamente. Para el nivel 7, la media fue 20,58 s con intervalo de confianza del 95 % [19,60 s, 21,48 s]. La tabla completa de escalado y sus intervalos está en `results/classical-pddl-scaling.csv`. Estos tiempos dependen del equipo y las condiciones de ejecución.

El piloto anterior del método directo obtuvo 8 planes válidos en 300 ejecuciones. Usó otro conjunto y un límite de 900 tokens, por lo que no debe mezclarse con el resultado oficial. Sus datos están en `results/direct-summary.csv`.

### Scorecard parcial

| Métrica | Clásico | LLM directo | Híbrido |
|---|---|---|---|
| Planes válidos | 300/300 | 1/300 | Pendiente |
| Validez por semilla e intervalos de Wilson | 100/100 en cada semilla [96,3 %, 100 %] | 0/100 [0 %, 3,7 %]; 1/100 [0,18 %, 5,45 %]; 0/100 [0 %, 3,7 %] | Pendiente |
| Calidad | BFS garantiza longitud óptima bajo el modelo y costos unitarios | Un solo plan válido, muestra insuficiente para comparar calidad | Pendiente |
| Fallos | Ninguno observado | 299 inválidos, primer fallo registrado | Pendiente |

Las mismas 100 instancias se repiten en cada semilla. Los intervalos se calculan por semilla, no sobre 300 instancias independientes. Pendiente: completar el Scorecard con el híbrido y su ablación.

La [validez por nivel](fig/01-validity.png) y la [diferencia pareada](fig/02-paired-difference.png) utilizan intervalos bootstrap del 95 % por instancia. Al observar solo ceros o solo unos, el intervalo bootstrap tiene anchura cero; esto no implica certeza. El Scorecard calculado está en `results/official-comparison-v2/`. Las otras figuras muestran las [categorías de fallo](fig/03-direct-failures.png), los [tiempos individuales](fig/04-timing.png) y la [longitud relativa de los planes válidos](fig/05-plan-length.png). La figura de calidad incluye una sola ejecución válida del método directo. Los tiempos miden trabajos distintos y no se deben comparar directamente.

## Análisis de fallos

El verificador registra solo el primer fallo por ejecución. En la ejecución directa oficial, 220 de las 299 ejecuciones inválidas fallaron primero al intentar cargar cuando el camión no estaba en la ubicación indicada. Dos respuestas alcanzaron el límite de salida y se clasificaron como truncadas. Las categorías por nivel y semilla están en `results/direct-final-summary.csv`.

BFS no tuvo fallos en estas 300 ejecuciones. Esto no establece que esté libre de fallos en otras instancias ni que el modelo PDDL siempre corresponda al problema original. Pendiente: taxonomía del híbrido y análisis de errores de traducción que podrían pasar inadvertidos sin contrastar con el JSON original.

## Aspectos en los que pudimos ser injustos

Los resultados dependen de la distribución de instancias, del modelo, del prompt y de los parámetros elegidos. El método directo no recibió una oportunidad de reparación tras la verificación. Los intervalos por semilla describen la incertidumbre por instancia bajo sus supuestos y no garantizan representatividad para otros problemas. El tiempo depende del equipo y su carga. Los resultados del piloto no son comparables directamente con los oficiales.

## Recomendación para el despliegue

Pendiente: comparar los tres enfoques y la ablación antes de formular una recomendación, sus condiciones de supervisión y la evidencia que podría cambiarla.

## Qué haríamos con tres meses más

Pendiente.
