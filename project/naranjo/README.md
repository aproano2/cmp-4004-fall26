# Planificación logística

Proyecto final de CMP 4004: comparación entre búsqueda en anchura, planificación directa con un LLM y traducción de lenguaje natural a PDDL mediante un LLM seguida de búsqueda. El proyecto está en desarrollo. La evaluación del método directo es provisional.

## Formato compartido de las instancias

Cada instancia es un objeto JSON con un identificador único `id`, una lista de ubicaciones `locations`, una lista de rutas bidireccionales `roads` (pares de ubicaciones), un objeto `trucks` que relaciona cada camión con su ubicación inicial, una capacidad entera `capacity` por camión y un objeto `packages` que relaciona cada paquete con sus ubicaciones de origen `origin` y destino `destination`. Consulte `data/example.json`.

Los paquetes empiezan en sus lugares de origen, fuera de los camiones. Un plan es válido si todos los paquetes terminan fuera de un camión y en su destino. Un camión puede circular por una ruta en cualquier dirección, cargar un paquete que esté en su ubicación si tiene capacidad, o descargar un paquete que transporte en su ubicación. Cada acción cuesta un paso.

Cada plan es un objeto JSON con una lista `actions`. Las acciones tienen las siguientes formas:

```json
[
  {"action": "load", "truck": "t1", "package": "p1", "location": "a"},
  {"action": "drive", "truck": "t1", "from": "a", "to": "b"},
  {"action": "unload", "truck": "t1", "package": "p1", "location": "b"}
]
```

## Enfoque clásico (BFS)

`code/classical.py` hace una búsqueda en anchura sobre el espacio de estados (posición de cada camión y de cada paquete). Como todas las acciones cuestan un paso, devuelve un plan de longitud mínima si existe, o `unsolvable` si agotó los estados alcanzables. La garantía depende de terminar dentro de los límites de expansiones y de tiempo; si no, la fila tiene estado `limit` y no tiene plan. El BFS es determinista: `--repeats` repite la búsqueda solo para medir la variación del tiempo, y la repetición se guarda en el campo `seed` para reutilizar el verificador y el análisis del enfoque directo.

```sh
python -m unittest discover -s code -p 'test_classical.py' -v
python code/classical.py data/direct-eval.json --output results/classical-eval-new.jsonl --repeats 3 --ground-truth data/direct-eval-optimal-new.json
python code/evaluate_direct.py data/direct-eval.json results/classical-eval-new.jsonl results/classical-evaluated-new.jsonl
python code/analyze_direct.py data/direct-eval.json results/classical-evaluated-new.jsonl results/classical-summary-new
```

Los archivos registrados son `results/classical-eval.jsonl`, `results/classical-evaluated.jsonl` y `results/classical-summary.{json,csv}`. `data/direct-eval-optimal.json` contiene la longitud óptima de cada instancia (ground truth). Los 300 planes del BFS son válidos según el verificador.

### Variante con PDDL y pyperplan

El BFS es el brazo clásico oficial. Como variante y como base del enfoque híbrido, el mismo problema se modela en PDDL y se resuelve con pyperplan 2.1 (`pip install -r requirements.txt`). El dominio está en `data/logistics-domain.pddl`. STRIPS no tiene números, por lo que la carga de cada camión se representa con objetos de nivel `n0` … `nc`, con `c` igual a la capacidad. `code/pddl.py` traduce cada instancia JSON a un problema PDDL y los planes de pyperplan de vuelta a JSON. `code/pyperplan_arm.py` ejecuta cada búsqueda en un proceso separado para poder aplicar el tiempo límite, que incluye el análisis y la instanciación (*grounding*).

Se usan dos configuraciones:

- `astar` con `lmcut`: LM-cut es admisible, por lo que el plan es óptimo, igual que con el BFS.
- `gbf` con `hff`: búsqueda voraz, más rápida pero sin garantía de optimalidad.

```sh
python -m unittest discover -s code -p 'test_pyperplan_arm.py' -v
python code/pyperplan_arm.py data/direct-eval.json --output results/pyperplan-astar-lmcut-new.jsonl --search astar --heuristic lmcut --repeats 3
python code/pyperplan_arm.py data/direct-eval.json --output results/pyperplan-gbf-hff-new.jsonl --search gbf --heuristic hff --repeats 3
python code/evaluate_direct.py data/direct-eval.json results/pyperplan-astar-lmcut-new.jsonl results/pyperplan-astar-lmcut-evaluated-new.jsonl
python code/analyze_direct.py data/direct-eval.json results/pyperplan-astar-lmcut-evaluated-new.jsonl results/pyperplan-astar-lmcut-summary-new
```

Repita los dos últimos comandos para `gbf-hff`. Los planes de pyperplan pasan por el mismo verificador independiente que los demás enfoques.

En la ejecución registrada (`results/pyperplan-*.jsonl`, `*-evaluated.jsonl` y `*-summary.{json,csv}`, tiempo límite de 60 s), todos los planes devueltos son válidos. `astar-lmcut` alcanzó el tiempo límite en 16 de las 75 ejecuciones del nivel 4 (6 instancias; en `provisional-l4-19`, solo en 1 de 3 repeticiones). Los 284 planes restantes tienen la misma longitud que el BFS. `gbf-hff` resolvió las 300 ejecuciones, pero 103 planes son más largos que el óptimo.

## Enfoque directo con LLM

Inicie Ollama por separado y tenga disponible `qwen2.5:3b`. Ejecute desde este directorio:

```sh
python -m unittest discover -s code -p 'test*.py' -v
ollama list
python code/direct.py data/example.json --output results/my-example.jsonl --seeds 1 --model-revision ID_DEL_MODELO
python code/export_direct_csv.py results/my-example.jsonl results/my-example.csv
```

Sustituya `ID_DEL_MODELO` por el ID que aparece en `ollama list` para el modelo usado. El programa registra este dato y lo incluye en la clave de caché, pero no verifica que corresponda al modelo cargado. Compruebe el ID antes de ejecutar o reanudar. El JSONL conserva las solicitudes, respuestas y errores; el CSV incluye cada registro completo en `row_json`. Para múltiples instancias use un arreglo JSON y, por ejemplo, `--seeds 1 2 3`.

Elija un nombre de salida nuevo para cada ejecución. Use `--resume` con los argumentos originales para completar pares de instancia y semilla que aún no tengan registro. Los registros de error y tiempo agotado también cuentan como completados. Para un nuevo intento, use otro archivo y conserve el original. Use `--bypass-cache` para generar respuestas nuevas. La caché guarda las respuestas originales y el tiempo de generación. En las filas nuevas, `elapsed_seconds` mide el tiempo de procesamiento de cada par de instancia y semilla y `generation_seconds` conserva el tiempo de la generación original, incluso si se leyó desde caché. Para comparar tiempos, distinga las filas con `cached: true`. Para ver todas las opciones, ejecute `python code/direct.py --help`.

El estado `ok` solo indica que la respuesta contiene una lista `actions`; `truncated` indica que se alcanzó el límite de salida. El verificador independiente comprueba las precondiciones y la meta. El tiempo límite corresponde al socket HTTP y no garantiza un límite de tiempo total.

### Evaluación provisional del enfoque directo

El archivo `data/direct-eval.json` contiene 100 instancias generadas con semilla 4004, 25 por cada nivel. Los niveles usan de 3 a 6 ubicaciones y de 1 a 4 paquetes. Para generar planes nuevos con las mismas opciones, ejecute:

```sh
python code/direct.py data/direct-eval.json --output results/direct-eval-new.jsonl --seeds 1 2 3 --model-revision ID_DEL_MODELO --temperature 0.2 --num-predict 900 --timeout 120 --bypass-cache
python code/export_direct_csv.py results/direct-eval-new.jsonl results/direct-eval-new.csv
python code/evaluate_direct.py data/direct-eval.json results/direct-eval-new.jsonl results/direct-evaluated-new.jsonl
python code/analyze_direct.py data/direct-eval.json results/direct-evaluated-new.jsonl results/direct-summary-new
python code/plot_direct.py results/direct-summary-new.json results/direct-validity-new.svg
```

Las llamadas se hacen secuencialmente. El conjunto es provisional y los resultados del enfoque directo no son una comparación entre los tres métodos.

El análisis produce JSON y CSV por nivel y semilla, con intervalos de Wilson del 95 % calculados sobre las instancias. Consulte `code/DIRECT_ANALYSIS.md` para los denominadores y las limitaciones. El verificador conserva las respuestas originales y registra el primer fallo de cada plan.

La ejecución provisional registrada produjo 8 planes válidos en 300 ejecuciones sobre 100 instancias repetidas con tres semillas. Los resultados y sus límites se describen en `REPORT.md`. Los archivos originales están en `results/direct-eval.jsonl`, `results/direct-eval.csv`, `results/direct-evaluated.jsonl`, `results/direct-summary.json`, `results/direct-summary.csv` y `results/direct-validity.svg`.
### Pruebas de prompts durante el desarrollo

Se probaron dos prompts con `data/example.json`, semilla 1, temperatura 0 y un límite de salida de 700 tokens. La primera respuesta desplazó un camión antes de cargar su paquete, por lo que fue inválida. El segundo prompt añadió una indicación para seguir el estado de cada camión y su carga, y cargar antes de circular. Su respuesta de seis acciones es válida según una revisión manual de este ejemplo. El segundo prompt también pide descargar solo en los destinos, aunque el dominio permite descargas intermedias. Las solicitudes y respuestas se guardaron en `results/direct-example.jsonl` y `results/direct-example-v2.jsonl`. Estas son observaciones de desarrollo, no resultados del experimento.

En `data/dev-two-packages.json`, un camión de capacidad 1 debe entregar dos paquetes. Con la segunda versión del prompt, el plan entregó solo el primero. Una tercera versión pidió comprobar todos los paquetes y volver por los que quedaran atrás. En la respuesta, el camión intentó cargar el segundo paquete en `a` mientras estaba en `b`, por lo que el plan también es inválido. Las respuestas y solicitudes están en `results/direct-dev-two-packages.jsonl` y `results/direct-dev-two-packages-v2.jsonl`. Ambas pruebas usaron la semilla 1, temperatura 0 y un límite de 700 tokens. La versión actual del prompt es la tercera.

Se probó una cuarta versión que pedía un borrador de razonamiento antes del plan. También intentó cargar el segundo paquete en `a` cuando el camión estaba en `b`. Se conservó esa prueba en `results/direct-dev-reasoning.jsonl` y se volvió a la tercera versión. Con esta versión, `results/direct-dev-current.jsonl` contiene una ejecución adicional de `data/example.json`; sus seis acciones son válidas según revisión manual. Estas pruebas no sustituyen la validación independiente.

Se repitió cinco veces la ejecución de `data/example.json` con la tercera versión, semilla 1, temperatura 0, límite de 700 tokens y `--bypass-cache`. Las cinco respuestas de texto fueron idénticas. Los registros están en `results/repeatability-1.jsonl` a `results/repeatability-5.jsonl`. Esta observación corresponde a un solo caso y una sola configuración.
