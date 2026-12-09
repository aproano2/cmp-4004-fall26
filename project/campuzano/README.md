# Capstone: word ladders resueltas de tres formas

Brazos: BFS (clásico), `qwen2.5:3b` (LLM) e híbrido (el código ofrece jugadas legales, el LLM elige).

## Reproducir

Requiere Python 3.10+ con `numpy`, `pandas` y `matplotlib`. Desde la carpeta `code/`:

```bash
pip install numpy pandas matplotlib
python test_ladder.py
python run.py main      # regenera results/runs.csv
python analyze.py       # regenera results/summary.md y fig/
```

Con `.llm_cache/` incluida, `run.py main` no necesita Ollama: repite las respuestas y tiempos guardados.
Los tiempos de BFS y de las dos ablaciones se miden en cada corrida y varían entre máquinas.

Para volver a llamar al modelo: instalar Ollama, `ollama pull qwen2.5:3b`, borrar `.llm_cache/` y repetir.

Opcional (requieren Ollama o caché):

```bash
python run.py dev       # selección de prompt en 12 instancias de desarrollo
python run.py repro     # reproducibilidad, siempre sin caché (requiere Ollama)
```

## Datos

- `data/words4.txt`: 2 159 palabras inglesas de 4 letras, solo formas base en minúscula, extraídas del
  diccionario Hunspell `en_US.dic` que distribuye RStudio.
- `data/instances.json`: 100 instancias (25 por distancia óptima 2, 3, 4 y 6) con una solución de referencia.
- `data/dev.json`: 12 instancias aparte para elegir el prompt.

`python make_data.py` regenera las instancias (semilla 4004) a partir de `words4.txt`.
