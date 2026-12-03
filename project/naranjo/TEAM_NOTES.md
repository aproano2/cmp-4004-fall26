# Notas de coordinación

## Interfaces actuales

El formato de instancias y acciones está documentado en `README.md` y ejemplificado en `data/example.json`. `code/direct.py` ya consume ese formato y produce un objeto de plan con `actions`. Los nombres de campos y de acciones son literales. Al cambiar la interfaz, actualicen juntos el generador, los tres enfoques y el verificador.

Las rutas son bidireccionales, cada acción cuesta un paso, la capacidad es por camión y las descargas intermedias están permitidas. La segunda versión del prompt directo pidió descargar únicamente en el destino. La versión actual eliminó esa restricción adicional.


## Conjunto de instancias

El conjunto oficial es `data/instances.json`, generado con
`python3 code/generate_instances.py --packages 2 4 6 7`
(sha256 `625206858b79caaca2239bf3eae297abd8b73e972281847163881b090e054071`).
Son 4 ubicaciones conectadas, 2 camiones, capacidad 2 por camión y 25 instancias por nivel.
El campo `level` es el número de paquetes. Cada instancia tiene su propia semilla,
así que cambiar un nivel no altera los demás. No se debe regenerar ni editar a mano.

Los cuatro niveles son definitivos. El piloto con nuestro BFS sobre PDDL (`code/classical_pddl.py`)
resolvió las 25 instancias del nivel 7 dentro del límite de 120 s (ver "Ejecuciones registradas").
`data/direct-eval.json` y sus ejecuciones (del LLM y de `classical.py`/`pyperplan_arm.py`) quedan
como pruebas de desarrollo, no como resultados del experimento.

## Decisiones del equipo (2026-12-01)

- **Enfoque clásico oficial:** BFS propio sobre PDDL, `code/classical_pddl.py`, con el dominio
  `data/pddl/domain.pddl` y el conversor `code/to_pddl.py`. Es lo que planteaba la propuesta
  (PDDL + BFS propio, pyperplan solo para leer) y el híbrido lo necesita para resolver el PDDL
  que escribe el LLM.
- **BFS sobre JSON (`code/classical.py`, Andrés):** solo como verificación cruzada de los largos
  óptimos (`code/crosscheck_optimal.py`). Es una implementación independiente.
- **No se repiten A* + LM-cut ni búsqueda voraz + hFF** sobre el conjunto oficial: la rúbrica no
  los pide. Sus corridas sobre `data/direct-eval.json` se conservan como pruebas de desarrollo.
  `data/logistics-domain.pddl` y `code/pddl.py` quedan solo para esas pruebas; el trabajo nuevo
  usa `data/pddl/domain.pddl` y `code/to_pddl.py`, para no tener dos modelos.
- **Condiciones comunes:** las 100 instancias de `data/instances.json`, el mismo verificador
  (`code/evaluate_direct.py`), 120 s por instancia y 3 semillas en todos los enfoques.
- **Roles:** Diego, enfoque clásico y datos; Andrés, híbrido y ablación; Nicolás, integración,
  evaluación conjunta (Scorecard, figuras) e informe.

## Interfaz para el híbrido: `solve()`

```python
from classical_pddl import solve, DEFAULT_DOMAIN
res = solve(DEFAULT_DOMAIN, ruta_al_problema_pddl, time_limit=120)
```

- `res["status"]`: `ok`, `no_plan` (agotó los estados: el problema no tiene plan),
  `timeout` o `error` (pyperplan no pudo leer o instanciar el PDDL; detalle en `res["error"]`).
- `res["plan"]`: plan en el formato compartido (`{"actions": [...]}`) o `None`.
- También devuelve `plan_length`, `expanded`, `generated`, `stored`, `ground_seconds`,
  `search_seconds` y `elapsed_seconds`. El límite de tiempo incluye leer e instanciar.
- El plan es óptimo **para el PDDL que se le da**. Si el LLM tradujo mal la instancia, el plan
  resuelve otro problema: hay que validarlo siempre con `evaluate_plan` contra la instancia JSON
  original. Ese es el fallo silencioso que interesa medir en el híbrido.
- El LLM debe escribir solo el problema; el dominio es siempre `data/pddl/domain.pddl`.

## Ejecuciones registradas

### Enfoque directo, ejecución final (2026-12-01, Diego)

- Instancias: `data/instances.json` (sha256 6252…4071), 100 instancias × semillas 1, 2, 3 = 300 llamadas.
- Modelo: `qwen2.5:3b`, ID `357c53fb659c` (comprobado con `ollama list`), prompt v3 sin cambios.
- Parámetros: temperatura 0.2, `--num-predict 1500`, `--timeout 120`, sin `--bypass-cache`
  (las respuestas quedan en `.llm_cache/` y se pueden reproducir sin Ollama).
- Equipo: Windows, CPU AMD Ryzen 9 270 w/ Radeon 780M Graphics, 16 GB de RAM, Python 3.12 (`.venv312`).
- Estado de generación: 298 `ok`, 2 `truncated` (p6-13, p7-12), 0 `error`.
- Resultado del verificador: 1/300 planes válidos (p2, semilla 2). En los niveles 4, 6 y 7: 0/25 en cada semilla.
- Archivos: `results/direct-final.jsonl`, `-evaluated.jsonl`, `-summary.json/.csv`, `-validity.svg`.

Con 2 camiones el modelo queda en el piso desde el nivel más fácil, así que no se observa
una caída progresiva. Las 300 ejecuciones de `data/direct-eval.json` quedan como piloto del prompt.

### Piloto del enfoque clásico, nivel 7 (2026-12-01, Diego)

- Comando: `python code/classical_pddl.py data/instances.json --levels 7 --seeds 1 --output results/pilot-bfs-7.jsonl`
- BFS propio sobre PDDL (pyperplan solo lee e instancia), estados codificados como enteros de bits.
- Resultado: 25/25 `ok`, tiempo máximo 31.56 s, promedio 24.45 s, límite 120 s.
- Equipo: el mismo de la ejecución del enfoque directo (Ryzen 9 270, 16 GB).
- Decisión: el nivel 7 se mantiene; el conjunto de instancias queda cerrado.

### Enfoque clásico, ejecución final (2026-12-02, Diego)

- Comando: `python code/classical_pddl.py data/instances.json --output results/classical-pddl.jsonl`
  (semillas 1, 2, 3; límite 120 s por instancia, incluida la instanciación).
- Resultado: 300/300 `ok` y 300/300 válidos según `evaluate_direct.py`.
- Escalado (mediana por instancia): 2 paq. < 0,01 s; 4 paq. 0,05 s; 6 paq. 2,5 s; 7 paq. 21,2 s.
  Corrida más lenta: p7-09, 29,8 s. Variación del tiempo entre semillas: CV mediano 2,7 %.
  Estados expandidos idénticos entre semillas (BFS determinista).
- Verificación cruzada con el BFS sobre JSON (`code/classical.py`): 100/100 instancias con el
  mismo largo óptimo (`results/crosscheck-optimal.json`).
- Ground truth: `data/reference_plans.json`. Tabla de escalado: `results/classical-pddl-scaling.*`.
- Equipo: el mismo de las ejecuciones anteriores (Ryzen 9 270, 16 GB).s

## Integración y trabajo pendiente

Hechos: conjunto de instancias, verificador, enfoque directo (ejecución final) y enfoque clásico (ejecución final y verificación cruzada). Faltan: híbrido y ablación (Andrés), Scorecard, figuras e informe (Nicolás, con secciones 2 y 5 de Diego).

El verificador debe aplicar las precondiciones de cada acción y comprobar el estado final independientemente del LLM. El estado `ok` del generador directo solo confirma que se pudo extraer una lista `actions`, no que el plan sea válido. Conserven errores, tiempos y respuestas originales, incluidos los fallos, para el análisis.

El enfoque directo escribe un registro JSONL por instancia y semilla. `plan.actions` contiene las acciones, `status` describe la generación y `raw_response` conserva la respuesta de Ollama. `code/export_direct_csv.py` convierte los registros a CSV sin sustituir el JSONL. `truncated` identifica el límite de salida. Las filas con error también se conservan y `--resume` no las vuelve a ejecutar. El valor `model_revision` lo proporciona quien ejecuta el programa y no se verifica automáticamente. Los tiempos de generación originales se conservan cuando hay aciertos de caché; distingan estas filas al analizar latencia.

El proyecto requiere al menos 100 instancias en cuatro niveles de dificultad, tres semillas para componentes estocásticos, barras de error en agregados, una ablación del híbrido, una taxonomía de fallos para cada enfoque y al menos cinco figuras. Consulten `../capstone.md` para todos los requisitos y el formato de entrega, incluidos los resultados en CSV. Documenten los comandos para reproducir los resultados en el README.

Las ejecuciones sobre `data/direct-eval.json` son pruebas de desarrollo, no resultados del experimento. Conserven las ejecuciones y respuestas originales y registren la ayuda sustancial de IA en `AI_LOG.md`.
