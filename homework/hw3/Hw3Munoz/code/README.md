# Código del HW3 — Optimización

Todo se corre desde la carpeta `barrera/`. Requiere Python ≥ 3.10 con `numpy`,
`pandas`, `matplotlib` y `pytest` (el mismo entorno de los duelos anteriores). El
brazo LLM además necesita Ollama abierto con `qwen2.5:3b` descargado.

| Archivo | Qué hace | Origen |
|---|---|---|
| `problems.py` | `Budget` (copiado de la semana 11), Rastrigin, Rosenbrock, instancias TSP, presupuestos y umbrales de éxito | Budget: studio sem. 11 |
| `continuous.py` | GA real, SA, PSO, ABC, random search, hill climbing con reinicios | GA, SA, HC: **desde cero**; PSO, ABC: adaptados del studio |
| `tsp_algs.py` | GA (OX), SA (2-opt), ACO, ABC discreto, random search, NN + 2-opt, mejor tour conocido | GA, SA, ABC-TSP: **desde cero**; ACO: adaptado del studio |
| `run_experiments.py` | Parte 2: bake-off (20 semillas), grilla del GA, GA ajustado | |
| `funsearch.py` | Parte 3: esqueleto constructivo, sandbox, evaluador, bucle FunSearch, GA sobre parámetros | |
| `run_llm_arm.py` | Parte 3: corre GA-params, FunSearch y la evaluación en instancias nuevas | |
| `llm.py` | Cliente Ollama con caché en `.llm_cache/` (el mismo del HW2) | HW2 |
| `analyze.py` | Tablas resumen, prueba de Mann–Whitney y todas las figuras | |
| `tests/test_all.py` | 38 tests: presupuesto exacto, tours válidos, sandbox, contabilidad del LLM | |

```bash
python -m pytest code/tests -q              # 38 tests
python code/run_experiments.py all          # Parte 2 (~12 min con 2 núcleos)
python code/run_llm_arm.py all              # Parte 3 (requiere Ollama)
python code/analyze.py                      # tablas y figuras
```

Semillas: bake-off 100–119, grilla 200–204, GA-params 300–309, FunSearch corridas 0–4.
El piloto que fijó la temperatura final del SA usó las semillas 0–2.
