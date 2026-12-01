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


## Integración y trabajo pendiente

Nicolás trabaja en el enfoque directo con LLM. Los demás integrantes pueden repartirse el planificador clásico, el verificador independiente, el enfoque híbrido, los datos y la evaluación como prefieran. Aún faltan esas implementaciones, las instancias finales, el análisis y las figuras.

El verificador debe aplicar las precondiciones de cada acción y comprobar el estado final independientemente del LLM. El estado `ok` del generador directo solo confirma que se pudo extraer una lista `actions`, no que el plan sea válido. Conserven errores, tiempos y respuestas originales, incluidos los fallos, para el análisis.

El enfoque directo escribe un registro JSONL por instancia y semilla. `plan.actions` contiene las acciones, `status` describe la generación y `raw_response` conserva la respuesta de Ollama. `code/export_direct_csv.py` convierte los registros a CSV sin sustituir el JSONL. `truncated` identifica el límite de salida. Las filas con error también se conservan y `--resume` no las vuelve a ejecutar. El valor `model_revision` lo proporciona quien ejecuta el programa y no se verifica automáticamente. Los tiempos de generación originales se conservan cuando hay aciertos de caché; distingan estas filas al analizar latencia.

El proyecto requiere al menos 100 instancias en cuatro niveles de dificultad, tres semillas para componentes estocásticos, barras de error en agregados, una ablación del híbrido, una taxonomía de fallos para cada enfoque y al menos cinco figuras. Consulten `../capstone.md` para todos los requisitos y el formato de entrega, incluidos los resultados en CSV. Documenten los comandos para reproducir los resultados en el README.

Antes del experimento, acuerden el conjunto de instancias, la medición de tiempos y las condiciones comunes. Prueben más casos de desarrollo antes de fijar el prompt. Las ejecuciones actuales son pruebas de desarrollo, no resultados del experimento. Conserven las ejecuciones y respuestas originales y registren la ayuda sustancial de IA en `AI_LOG.md`.
