# HW3 — Optimization

Daniela Urbina, Estefanía Solórzano y Sol Segovia.

Resultados y discusión en [REPORT.md](REPORT.md) y registro de asistencia en [AI_LOG.md](AI_LOG.md).

## Reproducir

Usamos Python 3.14.7, NumPy 2.5.2 y Matplotlib 3.11.1. Ejecutar desde la raíz del proyecto.

```powershell
python -m pip install numpy matplotlib
python -B .\code\run_continuous.py
python -B .\code\benchmark_continuous.py
python -B .\code\plot_continuous.py
python -B .\code\benchmark_tsp.py
python -B .\code\plot_tsp.py
python -B .\code\hyper_pso.py
python -B .\code\llm_tuner.py
python -B .\code\plot_tuner.py
```

`run_continuous.py` es una prueba corta de 120 evaluaciones. Los benchmarks completos usan 10.000 por corrida. El de TSP toma varios minutos en CPU.

El ajustador reproduce las respuestas guardadas en `.llm_cache/tuner_final/` y vuelve a evaluar PSO. El archivo `run_metadata.json` identifica el modelo Qwen2.5 3B, su digest y el backend de CPU. `python -B .\code\llm_tuner.py --live` consulta a Ollama local para las respuestas faltantes si el modelo está instalado. Los tiempos de las consultas guardadas corresponden a la inferencia original.

## Archivos de resultados

- `continuous_runs.csv` y `tsp_runs.csv` guardan el costo final de cada semilla. Los archivos `*_traces.csv` guardan un valor acumulado por evaluación. En TSP se incluye la ablación.
- `pso_hyper_runs.csv` tiene los 25 pares de parámetros con cinco semillas por par.
- `tuner_configs.csv`, `tuner_seed_runs.csv` y `tuner_test.csv` guardan las configuraciones, las corridas por semilla y la validación del ajustador.
- Los sufijos `_piloto` y `_sin_restriccion` identifican pruebas previas. Los archivos de cafetería son el [experimento adicional](APENDICE_CAFETERIA.md).

