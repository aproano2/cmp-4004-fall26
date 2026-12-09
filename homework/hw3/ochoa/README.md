# HW3 · Optimization: Salazar, Ochoa, Chano

Trabajo del equipo (Daniel Salazar, Andretty Ochoa, Jalil Chano) para la [HW3](../hw-3-optimization.md). La entrega final es una copia de esta carpeta en `homework/hw3/<apellido>/`, con un PR por estudiante.

**Para leer:** [`REPORT.md`](REPORT.md) (el reporte) y [`presentacion_hw3.ipynb`](presentacion_hw3.ipynb) (la presentación para la clase, con salidas). Los números están tabulados en [`results/resumen.md`](results/resumen.md).

## Cómo reproducir

```
python -m venv .venv && .venv\Scripts\activate
pip install numpy scipy matplotlib pytest requests nbformat nbclient ipykernel
cd code
python -m pytest tests -q                 # 258 pruebas
python correr_todo.py                     # 510 corridas, unos 3 min con 16 procesos
python experimento_rotacion.py            # Rastrigin rotada y desplazada, ~2 min
python experimento_escalado.py            # TSP 20/30/50/100 × 10 instancias, ~10 min
python estudio_hiper.py                   # GA: 160 corridas, ~6 min
python brazo_llm.py                       # necesita Ollama con qwen2.5:3b; usa .llm_cache/
python figuras.py && python figuras_llm.py && python figura_escalado.py
python resumen.py
python construir_notebook.py              # regenera y ejecuta el notebook
```

Con `.llm_cache/` presente, `brazo_llm.py` reproduce exactamente las mismas respuestas del modelo sin llamarlo.

## Qué hay en cada lugar

| Archivo | Qué es | Autor |
|---|---|---|
| `code/budget.py`, `problemas.py`, `correr_todo.py`, `baselines.py` | Arnés común, 9 problemas, runner y baselines | Daniel |
| `code/alg_ga.py`, `alg_sa.py`, `estudio_hiper.py` | GA y SA desde cero, estudio de hiperparámetros | Andretty |
| `code/alg_pso.py`, `alg_abc.py`, `alg_aco.py`, `figuras.py` | Enjambre adaptado de la semana 11, figuras | Jalil |
| `code/llm_ollama.py`, `evaluador_heuristicas.py`, `brazo_llm.py`, `figuras_llm.py` | Brazo LLM (opción A) | Daniel |
| `code/experimento_rotacion.py`, `experimento_escalado.py`, `figura_escalado.py`, `resumen.py`, `construir_notebook.py` | Experimentos extra (rotación, desplazamiento, escalado), pruebas estadísticas, tablas y notebook | Daniel |
| `code/tests/` | Pruebas (los CSV de `datos_prueba/` son sintéticos, solo para probar figuras) | todos |
| `results/` | CSV crudos: todas las semillas y configuraciones | — |
| `fig/` | Figuras PNG | — |
| `.llm_cache/` | Todas las respuestas del LLM (418: las 390 de la corrida final y 28 de la primera corrida, antes de corregir el evaluador, que dejamos por transparencia) | — |
| `equipo/` | División del trabajo, guía PDF e issues (material interno, no va en la entrega) | Daniel |
