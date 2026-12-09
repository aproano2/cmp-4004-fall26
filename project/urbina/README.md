# Capstone Project - Rutas cortas en mapas

Comparamos A*, un modelo de lenguaje local y un método híbrido en 120 mapas con obstáculos. Usamos BFS para calcular el costo óptimo de referencia de cada mapa y un verificador para comprobar si las rutas cumplen las reglas.

## Requisitos

Probado con Python 3.14.7 y Matplotlib 3.11.1. Ejecuta los comandos desde la raíz del proyecto en PowerShell.

```powershell
python -m pip install matplotlib==3.11.1
```

## Regenerar las tablas y figuras del informe

Los CSV incluidos en `results/` conservan las corridas originales. Estos comandos usan esos archivos para regenerar las cinco figuras, el resumen del LLM y la tabla comparativa. Funcionan sin iniciar Ollama.

```powershell
python .\code\graficar_optimalidad.py
python .\code\resumen_llm.py
python .\code\graficar_llm.py
python .\code\graficar_hibrido.py
```

Las figuras quedan en `fig/`. Las tablas se escriben en `results/llm_resumen.md` y `results/scorecard.md`.

## Repetir el benchmark del método clásico

```powershell
New-Item -ItemType Directory -Force -Path data, results, fig | Out-Null
python .\code\generar_mapas.py
python .\code\benchmark_clasico.py
```

`generar_mapas.py` reconstruye los 120 mapas y sus costos óptimos de BFS en `data/mapas.json`. `benchmark_clasico.py` escribe `results/classical.csv`. El resultado esperado es **120 rutas válidas y 120 óptimas**. Los tiempos en `time_ms` pueden variar entre corridas. Para conservar los tiempos originales del informe, repite el benchmark en una copia del proyecto.

## Repetir el piloto y el benchmark del LLM

Las consultas nuevas usan [Ollama](https://ollama.com) con `qwen2.5:3b`.

```powershell
ollama pull qwen2.5:3b
python -m aicourse.doctor
python .\code\generar_piloto.py
python .\code\probar_prompts.py
python .\code\benchmark_llm.py --out results/llm_replay.csv
```

- `generar_piloto.py` crea los 8 mapas de `data/mapas_piloto.json` con la semilla 99. Estos mapas se usan para elegir el prompt.
- `probar_prompts.py` evalúa las cuatro versiones y escribe `results/llm_prompts_piloto.csv`. La versión elegida se fija en `PROMPT_FINAL` dentro de `code/prompts_llm.py`.
- `benchmark_llm.py` evalúa los 120 mapas con las semillas 1, 2 y 3 y temperatura 0.5. La repetición se guarda en `results/llm_replay.csv`.

La verificación desde `.llm_cache/` recuperó **359 de las 360 respuestas** del benchmark. El caso `9x9_s11_06` con semilla 1 se vuelve a consultar porque el timeout original quedó registrado como error y los errores no se guardan en la caché. Si Ollama está activo, el reintento puede tardar hasta 5 minutos.

Las cifras del informe usan `results/llm.csv`, que conserva la corrida original y el tiempo de ese timeout.

## Repetir el híbrido y la ablación

El híbrido usa las rutas y los tiempos de `results/llm.csv`, incluido con la corrida original. Por eso este paso funciona sin iniciar Ollama.

```powershell
python .\code\test_hibrido.py
python .\code\hibrido.py
```

`test_hibrido.py` comprueba que la ablación expande los mismos nodos que A*, que el híbrido puede confirmar una ruta óptima o mejorar una ruta más larga y que usa A* cuando recibe una ruta inválida.

`hibrido.py` escribe `results/hybrid.csv` con la cota del LLM y `results/ablation.csv` sin la cota. Cada archivo contiene 360 filas. Ambas variantes deben dar **360 rutas válidas y óptimas**. El híbrido expande **13.636 nodos** y la ablación **13.680**. El tiempo de búsqueda (`astar_time_ms`) puede variar entre corridas. Para conservar los tiempos originales, ejecuta esta repetición en una copia del proyecto.
