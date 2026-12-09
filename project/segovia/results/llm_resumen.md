Fuente: `results/llm.csv` — 360 corridas, prompt v3, modelo qwen2.5:3b, temperatura 0.5, semillas 1, 2, 3.

### LLM por tamaño

Válidas y óptimas: % con IC de Wilson 95 %. Entre semillas: media ± desviación estándar de las tres corridas. Tiempo y pasos extra: media ± IC 95 %.

| Tamaño | n | Válidas | Óptimas | Válidas entre semillas | Tiempo por consulta (s) | Pasos extra (válidas no óptimas) |
|---|---|---|---|---|---|---|
| 5×5 | 90 | 1.1 % [0.2, 6.0] | 1.1 % [0.2, 6.0] | 1.1 ± 1.9 | 1.01 ± 0.17 | — (n=0) |
| 7×7 | 90 | 1.1 % [0.2, 6.0] | 1.1 % [0.2, 6.0] | 1.1 ± 1.9 | 1.19 ± 0.04 | — (n=0) |
| 9×9 | 90 | 0.0 % [0.0, 4.1] | 0.0 % [0.0, 4.1] | 0.0 ± 0.0 | 4.79 ± 6.55 | — (n=0) |
| 11×11 | 90 | 0.0 % [0.0, 4.1] | 0.0 % [0.0, 4.1] | 0.0 ± 0.0 | 1.83 ± 0.06 | — (n=0) |
| Todos | 360 | 0.6 % [0.2, 2.0] | 0.6 % [0.2, 2.0] | 0.6 ± 0.5 | 2.20 ± 1.64 | — (n=0) |

### Taxonomía de fallos del LLM

| Categoría | Corridas | % | ¿Se detecta sin BFS? |
|---|---|---|---|
| óptima | 2 | 0.6 % | — |
| choca con muro | 339 | 94.2 % | Sí |
| salto o diagonal | 18 | 5.0 % | Sí |
| error del backend | 1 | 0.3 % | Sí |
