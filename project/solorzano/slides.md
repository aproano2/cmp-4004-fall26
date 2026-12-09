---
marp: true
theme: default
paginate: true
---

# Rutas cortas en grillas con obstáculos

**Capstone Project · Inteligencia Artificial (CMP-4004)**

Estefania Solorzano · Daniela Urbina · Sol Segovia

¿Una ruta sugerida por un LLM le ahorra suficiente búsqueda a A* para justificar el tiempo de consultarlo?

---

# Problema y método clásico

- **120 mapas** con solución, de 5x5 a 11x11. Cada paso horizontal o vertical cuesta 1.
- El verificador revisa si la ruta se puede recorrer. **BFS** calcula el costo mínimo de referencia.
- **A\* con Manhattan** prioriza por `g + h` y encontró **120/120 rutas óptimas**.

![w:660 Optimalidad de A* por tamaño](fig/optimalidad_clasico.png)

---

# LLM local

- Probamos **4 prompts en 8 mapas piloto**. Elegimos v3, con un ejemplo resuelto, porque fue el único con una ruta válida.
- Evaluamos `qwen2.5:3b` con Ollama, usando **3 semillas por mapa** y temperatura **0.5**.
- En **360 consultas** hubo **2 rutas óptimas**, 339 choques con muros, 18 saltos o diagonales y 1 timeout.

![w:690 Fallos del LLM por categoría](fig/llm_fallos_por_categoria.png)

---

# Híbrido con cota verificada

1. El LLM propone una ruta y el verificador revisa sus pasos.
2. Si la ruta es válida, A* usa su costo `U` como cota y descarta nodos con `g + h ≥ U`.
3. A* devuelve una ruta más corta si la encuentra. Si agota la búsqueda, devuelve la propuesta verificada.
4. Si la propuesta es inválida o falta la respuesta, se ejecuta A* normal.

---

# Ablación de la cota

**360/360 rutas óptimas** con ambos modos.

| Variante | Nodos expandidos |
|---|---:|
| Con cota | 13.636 |
| Sin cota | 13.680 |

El ahorro de **44 nodos (0,32%)** vino de dos propuestas válidas.

![w:690 Nodos expandidos con y sin cota](fig/nodos_con_sin_cota.png)

---

# Resultados y recomendación

| Método | Rutas óptimas | Mediana del tiempo |
|---|---:|---:|
| A* | 120/120 | 0,041 ms |
| LLM | 2/360 | 1269 ms |
| Híbrido | 360/360 | 1269 ms |

**Usar A\* para estas grillas.** El ahorro de búsqueda del híbrido fue pequeño frente al tiempo de consultar al modelo.

![w:620 Tiempo por tamaño de los tres métodos](fig/tiempo_total_por_tamano.png)