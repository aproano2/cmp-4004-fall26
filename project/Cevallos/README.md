# Nim con Minimax y un LLM

**Autores** · Martín Cevallos y Karen Villavicencio

Proyecto final de Inteligencia Artificial (CMP 4004, USFQ). Comparamos Minimax con poda alfa-beta y orden fijo, un LLM que propone una jugada y un híbrido que usa al LLM para ordenar las jugadas en la raíz. En 100 posiciones, el clásico y el híbrido alcanzaron 100 % de optimalidad y el LLM puro, 49,33 %. El híbrido exploró más nodos y añadió 5,093 segundos en promedio, incluida la consulta.

## Regenerar las tablas y figuras del informe

Desde la raíz del paquete o del repositorio, entra en `project/Cevallos/`. Usa Python 3.10 o posterior. Estos comandos leen las 900 observaciones originales de `results/corridas.csv` y funcionan sin Ollama.

**macOS o Linux**

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -B code/analizar.py results/corridas.csv --tablas results/reproduccion --figuras fig/reproduccion
python -B code/scorecard.py results/corridas.csv --salida results/reproduccion/scorecard.csv
```

**Windows PowerShell**

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B code/analizar.py results/corridas.csv --tablas results/reproduccion --figuras fig/reproduccion
.\.venv\Scripts\python.exe -B code/scorecard.py results/corridas.csv --salida results/reproduccion/scorecard.csv
```

Compara por contenido `resumen.csv` y `scorecard.csv` en `results/reproduccion/` con sus equivalentes en `results/`. En `fig/reproduccion/` se generan las cinco figuras de optimalidad, escalamiento, tiempo total, ablación e incidencias. La presentación de las figuras puede variar según las versiones de Matplotlib y las fuentes disponibles.

## Repetir las decisiones desde la caché

El benchmark usa `data/posiciones.csv`, con 25 posiciones en cada uno de cuatro niveles. Se puede regenerar el conjunto con `python -B code/generar_posiciones.py`, que escribe el CSV con semilla 42.

```sh
python -B code/experimento.py data/posiciones.csv --modelo qwen2.5:3b --semillas 0 1 2 --temperatura 0.2 --salida results/replay.csv --referencias data/referencias_replay.csv --cache .llm_cache/benchmark --detener-por-error
```

En PowerShell, sustituye `python` por `.\.venv\Scripts\python.exe`. La salida debe contener 900 filas de datos, entre ellas 600 con `desde_cache=1`. Las jugadas, su optimalidad y los nodos deben coincidir con la corrida original. Esta repetición conserva la latencia archivada de la consulta y mide de nuevo la búsqueda. Para reproducir las cifras publicadas de tiempo, usa `results/corridas.csv`.

## Ejecutar una réplica con consultas nuevas

Inicia Ollama, ejecuta `ollama pull qwen2.5:3b` y usa el mismo comando con `--cache .llm_cache/nueva_corrida`, `--salida results/nueva_corrida.csv` y `--referencias data/nuevas_referencias.csv`. Repite el comando con las mismas rutas para reanudar una corrida interrumpida. Analiza el nuevo CSV con rutas de salida distintas de las originales.

`results/entorno.txt` documenta el entorno original. El dispositivo efectivo de inferencia quedó sin registrar. Si la réplica exige solo CPU, configura Ollama para tal fin y comprueba el dispositivo durante la ejecución.
