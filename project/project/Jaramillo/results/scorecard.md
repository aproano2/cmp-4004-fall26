| Eje | Clásico | LLM | Híbrido |
|---|---|---|---|
| Correctitud | 120/120 corridas; 100.0% [100.0, 100.0] | 0/360 corridas; 0.0% [0.0, 0.0] | 270/360 corridas; 75.0% [67.8, 82.5] |
| Costo | 0 nodos (mediana) | 1870 tokens (mediana) | 7275 tokens (mediana) |
| Latencia (mediana / p95) | 0.00103 s / 0.0307 s | 28.2 s / 41.1 s | 10.9 s / 92.1 s |
| Reproducibilidad | 1.00 respuestas distintas por instancia (máx 1) | 1.79 respuestas distintas por instancia (máx 3) | 0.78 respuestas distintas por instancia (máx 1) |
| Modo de fallo principal | ninguno observado | wrong-but-confident (caught by checker) | bad_partition |
