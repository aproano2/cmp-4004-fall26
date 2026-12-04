# Planificación logística: comparación de enfoques

Nicolás Naranjo · Andres Vega · Diego Changotasig

## 1. Problema y corrección

- Entregar paquetes con camiones, rutas y capacidad limitada.
- Acciones: cargar, conducir y descargar.
- Un simulador independiente comprueba cada acción y la meta.

## 2. Tres enfoques

- **Clásico:** BFS sobre PDDL. Encuentra un plan con mínimo número de acciones si termina y el modelo es fiel.
- **LLM directo:** `qwen2.5:3b` genera un plan JSON; el simulador lo comprueba.
- **Híbrido:** el LLM traduce la instancia a PDDL (no planifica), BFS lo resuelve, el simulador comprueba el plan contra la instancia original y, si falla, el error vuelve al LLM (2 intentos). Si no hay plan verificado, no responde.

## 3. Experimento oficial

- 100 instancias, 25 por nivel: 2, 4, 6 y 7 paquetes.
- Cuatro ubicaciones, dos camiones y capacidad dos por camión.
- Tres semillas. BFS usó un límite de 120 s por instancia; el LLM usó un tiempo límite de socket de 120 s.
- LLM: temperatura 0,2 y límite de 1500 tokens. El piloto anterior usó otro conjunto y no se mezcla con estos resultados.

## 4. Resultados: planes válidos

| Enfoque | Semilla 1 | Semilla 2 | Semilla 3 |
|---|---:|---:|---:|
| BFS | 100/100 | 100/100 | 100/100 |
| LLM directo | 0/100 | 1/100 | 0/100 |
| Híbrido | 35/100 | 57/100 | 60/100 |

- Intervalos de Wilson del 95 % por semilla: BFS [96,3 %, 100 %]; LLM [0 %, 3,7 %], [0,18 %, 5,45 %] y [0 %, 3,7 %]; híbrido [26,4 %, 44,7 %], [47,2 %, 66,3 %] y [50,2 %, 69,1 %].
- Híbrido: 146 de sus 152 planes son óptimos. La semilla 1 rinde menos porque declaró capacidad 3 en 38 traducciones.
- Las semillas usan las mismas instancias: no son 300 instancias independientes.
- Fuente: `results/classical-pddl-summary.csv`, `results/direct-final-summary.csv` y `results/hybrid-summary.csv`.

## 5. Escalado y fallos

- BFS: mediana por instancia de 0,003 s, 0,051 s, 2,50 s y 21,24 s para 2, 4, 6 y 7 paquetes.
- Nivel 7: tiempo medio 20,58 s, intervalo del 95 % [19,60 s, 21,48 s]. Fuente: `results/classical-pddl-scaling.csv`.
- En 220 de 299 ejecuciones directas inválidas, el primer fallo fue cargar cuando el camión estaba en otra ubicación. Dos salidas fueron truncadas.
- Híbrido por nivel: 79 %, 48 %, 40 % y 36 % de planes válidos. Cae de forma gradual, sin quedarse en el piso.
- Fallos del híbrido: todos son abstenciones detectables. PDDL ilegible (72), plan rechazado por el verificador (68), sin plan (5), tiempo agotado (3). [Figura](fig/07-hybrid-failures.png).
- [Validez por nivel](fig/01-validity.png) y [tiempos individuales](fig/04-timing.png). Los tiempos miden trabajos distintos.

## 6. Ablación del híbrido

| Variante | Válidos | Entregados pero inválidos |
|---|---:|---:|
| Completo | 152/300 | 0 |
| Sin reparación | 137/300 | 0 |
| Sin verificador | 150/300 | **85/300** |
| Sin BFS (= LLM directo) | 1/300 | 297/300 |

- BFS aporta +50 puntos; la reparación, +5 [2,7, 7,7].
- El verificador no aumenta los aciertos (+0,7), pero evita 85 respuestas incorrectas silenciosas: convierte errores en abstenciones.
- [Figura de la ablación](fig/06-hybrid-ablation.png) y [errores de traducción](fig/08-translation-errors.png).

## 6b. Limitaciones

- Los resultados dependen del conjunto, el modelo, el prompt y la máquina.
- El híbrido tuvo reparación y un prompt con ejemplo; el directo, no.
- Las descripciones se generan del JSON: un texto real sería más difícil de traducir.

## 7. Recomendación

Pendiente: comparar los tres enfoques y la ablación antes de recomendar uno para despliegue y definir su supervisión.
