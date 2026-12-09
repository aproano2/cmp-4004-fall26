# Sudoku y Killer Sudoku: clásico vs LLM vs híbrido

Capstone de CMP-4004 (USFQ, otoño 2026). Grupo: Kevin Barrera (00333576), Juan Pablo Bastidas
(00334808), Ayelén Jaramillo (00335334), Antonio Muñoz (00330788).

Un mismo problema resuelto de tres formas:

| Brazo | Qué hace |
|---|---|
| **Clásico** | CSP: AC-3 / MAC + backtracking con MRV (`code/solver.py`). Completo y sólido. |
| **LLM** | `qwen2.5:7b` local (Ollama) lee el puzzle en lenguaje natural, razona paso a paso y escribe la grilla. |
| **Híbrido** | El LLM traduce **una pista a la vez** a JSON; un verificador revisa esquema, sumas, teselado de jaulas y número de soluciones; repara el teselado con búsqueda clásica; localiza las pistas sospechosas y se las devuelve al LLM (máx. 5 rondas); el CSP resuelve. |

**Resultado principal (7B, 120 puzzles × 3 semillas):** clásico 100 %, LLM 0 %, híbrido 75 %
(IC 95 % 67–82 %), con 0 respuestas incorrectas aceptadas por el verificador.

## Reproducir desde un clon limpio

Requisitos: Python 3.10+. Para regenerar las respuestas del LLM, además [Ollama](https://ollama.com)
con `qwen2.5:7b` (y `qwen2.5:3b` para la comparación de tamaño).

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r code/requirements.txt
python -m pytest -q code/tests       # 10 tests

python code/make_data.py             # data/instances.jsonl (120 puzzles, determinista)
python code/run_benchmark.py --arm classical
```

### El headline SIN correr el LLM (desde la caché)

Todas las respuestas del LLM están en `.llm_cache/` (clave SHA-256 de backend, modelo, prompt,
temperatura y semilla). Con `LLM_BACKEND=replay` el código **solo** lee la caché y falla si
falta una entrada, así que cualquiera reproduce cada número sin GPU:

```bash
mv results results_original           # opcional: para comparar
export LLM_BACKEND=replay LLM_MODEL=qwen2.5:7b
python code/run_benchmark.py --arm all --seeds 0 1 2
python code/run_benchmark.py --arm hybrid --phrasing unseen --limit 5 --seeds 0 1 2
python code/run_benchmark.py --arm hybrid --levels K6 K9 --limit 10 --seeds 0 1 2 --noloc --norepair
python code/run_benchmark.py --arm hybrid --hybrid whole --limit 5 --seeds 0 1 2
python code/analyze.py                # results/summary_*.csv, results/scorecard.md, fig/*.png

export LLM_MODEL=qwen2.5:3b           # comparación de tamaño
python code/run_benchmark.py --arm hybrid --seeds 0 1 2 --out results/3b
python code/run_benchmark.py --arm llm    --seeds 0 1 2 --out results/3b
```

(Windows PowerShell: `$env:LLM_BACKEND="replay"; $env:LLM_MODEL="qwen2.5:7b"`.)

### Regenerar las respuestas del LLM

En Windows con Ollama corriendo: `powershell -ExecutionPolicy Bypass -File code/run_all.ps1`
(~11 h en una RTX 4060 de 8 GB). Corre los mismos comandos de arriba con el backend real y es
reanudable: cada fila se agrega a `results/<brazo>.csv` y lo ya hecho se salta. Al final escribe
`logs/DONE.txt`.

## Estructura

```
code/        sudoku.py (modelo, verificador, generador, texto), solver.py (CSP),
             llm.py (cliente con caché), arms.py (los 3 brazos + ablaciones),
             run_benchmark.py, analyze.py, make_data.py, tests/,
             requirements.txt, run_all.ps1 (benchmark completo en Windows)
data/        instances.jsonl: puzzle + solución única + nivel
results/     CSV crudos de todas las corridas (qwen2.5:7b) + resúmenes
  results/3b/ las mismas corridas con qwen2.5:3b (comparación de tamaño)
fig/         figuras (≥ 5)
.llm_cache/  transcripciones del LLM (evidencia)
REPORT.md, slides.md, AI_LOG.md
```

## Niveles de dificultad (20 puzzles cada uno)

| Nivel | Tipo | Pistas | Celdas vacías |
|---|---|---|---|
| L1 | 4x4 | 6 | 10 |
| L2 | 6x6 | 14 | 22 |
| L3 | 9x9 | 36 | 45 |
| L4 | 9x9 | 26 | 55 |
| K6 | Killer 6x6 | 4 | 32 |
| K9 | Killer 9x9 | 10 | 71 |
