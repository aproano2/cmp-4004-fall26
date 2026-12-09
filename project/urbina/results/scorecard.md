| Eje | A* (clásico) | LLM solo | Híbrido |
|---|---|---|---|
| Rutas válidas, IC Wilson 95% (A*: 120 mapas; LLM e híbrido: 360 corridas) | 120/120 = 100.0 % [96.9, 100.0] | 2/360 = 0.6 % [0.2, 2.0] | 360/360 = 100.0 % [98.9, 100.0] |
| Rutas óptimas (IC Wilson 95%) | 120/120 = 100.0 % [96.9, 100.0] | 2/360 = 0.6 % [0.2, 2.0] | 360/360 = 100.0 % [98.9, 100.0] |
| Garantía | Óptima por construcción (Manhattan admisible) | Ninguna; depende del verificador | Óptima por construcción; la sugerencia solo cambia el trabajo |
| Tiempo total por corrida, ms (mediana [P25, P75]) | 0.041 [0.026, 0.060] | 1269 [1046, 1594] | 1269 [1046, 1594] |
| Nodos expandidos (mediana [P25, P75]) | 34 [19, 51] | — | 34 [19, 51] |
| Pasos de más en rutas válidas (mediana) | 0 | 0 (n = 2) | 0 |
| Reproducibilidad | Determinista | Temperatura 0.5 y 3 semillas; respuestas en caché | Determinista dado el CSV del LLM |
| Fallos detectables sin BFS | No aplica (no falló) | Muros, saltos, formato, inicio/meta y error del backend: sí. Ruta más larga: solo con BFS o A* | Todos: el verificador decide si usa la cota y A* certifica el óptimo |
