# Planificación logística

Proyecto final de CMP 4004: comparación entre búsqueda en anchura, planificación directa con un LLM y traducción de lenguaje natural a PDDL mediante un LLM seguida de búsqueda. El conjunto oficial y las evaluaciones directa y clásica están completos; el híbrido y su ablación están pendientes.

## Formato compartido de las instancias

Cada instancia es un objeto JSON con un identificador único `id`, una lista de ubicaciones `locations`, una lista de rutas bidireccionales `roads` (pares de ubicaciones), un objeto `trucks` que relaciona cada camión con su ubicación inicial, una capacidad entera `capacity` por camión y un objeto `packages` que relaciona cada paquete con sus ubicaciones de origen `origin` y destino `destination`. Consulte `data/example.json`.

Los paquetes empiezan en sus lugares de origen, fuera de los camiones. Un plan es válido si todos los paquetes terminan fuera de un camión y en su destino. Un camión puede circular por una ruta en cualquier dirección, cargar un paquete que esté en su ubicación si tiene capacidad, o descargar un paquete que transporte en su ubicación. Cada acción cuesta un paso.

Cada plan es un objeto JSON con una lista `actions`. Las acciones tienen las siguientes formas:

```json
{"actions": [
  {"action": "load", "truck": "t1", "package": "p1", "location": "a"},
  {"action": "drive", "truck": "t1", "from": "a", "to": "b"},
  {"action": "unload", "truck": "t1", "package": "p1", "location": "b"}
]}
```

## Conjunto de instancias

El conjunto oficial, compartido por los tres enfoques, es `data/instances.json`: 100 instancias, 25 por nivel, con 4 ubicaciones conectadas, 2 camiones y capacidad 2 por camión. El nivel (`level`) es el número de paquetes: 2, 4, 6 y 7. Cada instancia tiene su propia semilla, derivada de la semilla base 4004, del número de paquetes y del índice. La regeneración se comprobó con Python 3.12; verifique el hash, ya que el comportamiento del generador aleatorio puede variar entre versiones de Python:

```sh
pip install -r requirements.txt
python code/generate_instances.py --packages 2 4 6 7 --output data/instances-check.json
# sha256 esperado: 625206858b79caaca2239bf3eae297abd8b73e972281847163881b090e054071
python code/to_pddl.py data/instances.json data/pddl-check
```

La propuesta planteaba 8 paquetes en el nivel más difícil. Un piloto mostró que BFS necesitaba unos 19 millones de estados, unos 327 s y 3,6 GB por instancia, así que el último nivel se fijó en 7 paquetes antes de correr el experimento. El piloto con nuestro BFS resolvió las 25 instancias del nivel 7 en un máximo de 31,6 s (`results/pilot-bfs-7.jsonl`).

## Enfoque clásico oficial: BFS propio sobre PDDL

El dominio está en `data/pddl/domain.pddl` y cada instancia en `data/pddl/{id}.pddl` (generados con `code/to_pddl.py`). STRIPS no tiene números, así que la carga de cada camión se representa con objetos de nivel `n0` … `nc` encadenados por `next`. pyperplan 2.1 solo lee e instancia el PDDL; la búsqueda en anchura está implementada en `code/classical_pddl.py`. Los estados se codifican como enteros de bits y la meta se comprueba al generar cada estado.

**Garantía.** Con costo unitario y un espacio de estados finito, si BFS termina dentro del límite de tiempo devuelve un plan con el menor número de acciones. Si agota los estados alcanzables, la instancia no tiene plan (`no_plan`). Si alcanza el límite (`timeout`), no se garantiza nada. La garantía es respecto al modelo PDDL, por eso todo plan pasa por el verificador independiente.

```sh
python -m unittest discover -s code -p 'test*.py' -v
python code/classical_pddl.py data/instances.json --output results/classical-pddl-new.jsonl
python code/evaluate_direct.py data/instances.json results/classical-pddl-new.jsonl results/classical-pddl-evaluated-new.jsonl
python code/analyze_direct.py data/instances.json results/classical-pddl-evaluated-new.jsonl results/classical-pddl-summary-new
python code/export_jsonl_csv.py results/classical-pddl-evaluated-new.jsonl results/classical-pddl-new.csv
python code/reference_plans.py data/instances.json results/classical-pddl-evaluated-new.jsonl data/reference_plans-new.json
```

Por defecto usa las semillas 1, 2 y 3 y un límite de 120 s por instancia, que incluye la instanciación. BFS es determinista: las semillas solo miden la variación del tiempo. `data/reference_plans.json` guarda el largo óptimo de cada instancia, que es el ground truth para medir la calidad de los planes del LLM y del híbrido.

La función `solve(domain_file, problem_file, time_limit)` de `code/classical_pddl.py` lee, instancia y resuelve un problema PDDL, y devuelve `status` (`ok`, `no_plan`, `timeout` o `error` si el PDDL no se puede leer), `plan` en el formato compartido, `plan_length` y estadísticas. El enfoque híbrido la usa para resolver el PDDL que escribe el LLM.

### Verificación cruzada de los óptimos

`code/classical.py` es un BFS independiente que trabaja directo sobre el JSON, sin PDDL. Se usa solo para confirmar los largos óptimos:

```sh
python code/classical.py data/instances.json --output results/crosscheck-bfs-json.jsonl --repeats 1 --time-limit 120 --max-expansions 20000000 --ground-truth results/crosscheck-bfs-json-optimal.json
python code/crosscheck_optimal.py data/reference_plans.json results/crosscheck-bfs-json-optimal.json results/crosscheck-optimal.json
```

### Pruebas de desarrollo del enfoque clásico (no oficiales)

Durante el desarrollo se corrieron, sobre el conjunto provisional `data/direct-eval.json`, el BFS sobre JSON (`results/classical-eval*.jsonl`, `results/classical-summary.*`) y dos buscadores de pyperplan con un dominio equivalente (`data/logistics-domain.pddl`, `code/pddl.py`, `code/pyperplan_arm.py`): A* con LM-cut alcanzó el límite de 60 s en 16 de 75 ejecuciones del nivel 4 y coincidió con el óptimo en las demás, y la búsqueda voraz con hFF resolvió las 300 ejecuciones, pero 103 planes fueron más largos que el óptimo (`results/pyperplan-*`). No forman parte del experimento y no se repitieron sobre el conjunto oficial.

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

### Evaluación oficial del enfoque directo

La ejecución oficial utiliza `data/instances.json`, las semillas 1, 2 y 3, `qwen2.5:3b`, temperatura 0.2 y un límite de 1500 tokens de salida. El identificador de modelo registrado fue `357c53fb659c`. El verificador aceptó 1 de 300 planes; `ok` en la generación no implica validez. La ejecución clásica oficial produjo 300 de 300 planes válidos; sus longitudes óptimas se cotejaron para las 100 instancias mediante el BFS independiente sobre JSON.

Para repetir la generación se necesita Ollama con el modelo indicado. Compruebe su identificador y use archivos nuevos para conservar la ejecución original:

```sh
ollama list
python code/direct.py data/instances.json --output results/direct-final-new.jsonl --seeds 1 2 3 --model-revision ID_DEL_MODELO --temperature 0.2 --num-predict 1500 --timeout 120 --bypass-cache
python code/export_direct_csv.py results/direct-final-new.jsonl results/direct-final-new.csv
python code/evaluate_direct.py data/instances.json results/direct-final-new.jsonl results/direct-final-evaluated-new.jsonl
python code/analyze_direct.py data/instances.json results/direct-final-evaluated-new.jsonl results/direct-final-summary-new
```

Los registros originales están en `results/direct-final.jsonl`, `results/direct-final.csv`, `results/direct-final-evaluated.jsonl` y `results/direct-final-summary.json`/`.csv`. El comando anterior solicita respuestas nuevas, sin usar la caché. Las respuestas y los tiempos pueden diferir de los originales. La comparación completa espera el híbrido y su ablación.

### Comparación y figuras oficiales

El Scorecard parcial está en `results/official-comparison-v2/scorecard.csv` y `.json`. Las figuras finales de los dos enfoques están en `fig/01-validity.png` a `fig/05-plan-length.png`. Para regenerarlos sin ejecutar los solvers, con el entorno Nix del proyecto:

```sh
nix develop --command python code/compare_official.py --output results/comparacion-nueva --figures fig/comparacion-nueva
```

Use nombres de directorios nuevos. El script comprueba las instancias y los registros originales, y guarda las figuras en el directorio indicado. Para una entrega, copie los PNG a `fig/` con nombres que no sobrescriban los existentes. Los intervalos de validez son bootstrap del 95 % sobre instancias, después de promediar las semillas de cada instancia. Un intervalo de anchura cero cuando todas las observaciones son iguales no implica certeza. Los tiempos de generación directa y de ejecución clásica miden trabajos distintos; las longitudes de planes se comparan solo entre planes válidos, de los cuales hay uno en el enfoque directo.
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

La ejecución provisional produjo 8 planes válidos en 300 ejecuciones sobre 100 instancias repetidas con tres semillas. Estos datos no son los resultados oficiales. Los archivos originales están en `results/direct-eval.jsonl`, `results/direct-eval.csv`, `results/direct-evaluated.jsonl`, `results/direct-summary.json`, `results/direct-summary.csv` y `results/direct-validity.svg`.
### Pruebas de prompts durante el desarrollo

Se probaron dos prompts con `data/example.json`, semilla 1, temperatura 0 y un límite de salida de 700 tokens. La primera respuesta desplazó un camión antes de cargar su paquete, por lo que fue inválida. El segundo prompt añadió una indicación para seguir el estado de cada camión y su carga, y cargar antes de circular. Su respuesta de seis acciones es válida según una revisión manual de este ejemplo. El segundo prompt también pide descargar solo en los destinos, aunque el dominio permite descargas intermedias. Las solicitudes y respuestas se guardaron en `results/direct-example.jsonl` y `results/direct-example-v2.jsonl`. Estas son observaciones de desarrollo, no resultados del experimento.

En `data/dev-two-packages.json`, un camión de capacidad 1 debe entregar dos paquetes. Con la segunda versión del prompt, el plan entregó solo el primero. Una tercera versión pidió comprobar todos los paquetes y volver por los que quedaran atrás. En la respuesta, el camión intentó cargar el segundo paquete en `a` mientras estaba en `b`, por lo que el plan también es inválido. Las respuestas y solicitudes están en `results/direct-dev-two-packages.jsonl` y `results/direct-dev-two-packages-v2.jsonl`. Ambas pruebas usaron la semilla 1, temperatura 0 y un límite de 700 tokens. La versión actual del prompt es la tercera.

Se probó una cuarta versión que pedía un borrador de razonamiento antes del plan. También intentó cargar el segundo paquete en `a` cuando el camión estaba en `b`. Se conservó esa prueba en `results/direct-dev-reasoning.jsonl` y se volvió a la tercera versión. Con esta versión, `results/direct-dev-current.jsonl` contiene una ejecución adicional de `data/example.json`; sus seis acciones son válidas según revisión manual. Estas pruebas no sustituyen la validación independiente.

Se repitió cinco veces la ejecución de `data/example.json` con la tercera versión, semilla 1, temperatura 0, límite de 700 tokens y `--bypass-cache`. Las cinco respuestas de texto fueron idénticas. Los registros están en `results/repeatability-1.jsonl` a `results/repeatability-5.jsonl`. Esta observación corresponde a un solo caso y una sola configuración.
