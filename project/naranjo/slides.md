# Planificación logística: comparación de enfoques

Nicolás Naranjo · Andres Vega · Diego Changotasig

## 1. Problema y corrección

- Entregar paquetes con camiones, rutas y capacidad limitada.
- Acciones: cargar, conducir y descargar.
- Un simulador independiente comprueba cada acción y la meta.

## 2. Tres enfoques

- **Clásico:** BFS sobre PDDL. Encuentra un plan con mínimo número de acciones si termina y el modelo es fiel.
- **LLM directo:** `qwen2.5:3b` genera un plan JSON; el simulador lo comprueba.
- **Híbrido previsto:** LLM genera PDDL, BFS lo resuelve y el simulador comprueba el plan contra la instancia original. Implementación y resultados: pendientes.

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
| Híbrido | Pendiente | Pendiente | Pendiente |

- Intervalos de Wilson del 95 % por semilla: BFS [96,3 %, 100 %]; LLM [0 %, 3,7 %], [0,18 %, 5,45 %] y [0 %, 3,7 %].
- Las semillas usan las mismas instancias: no son 300 instancias independientes.
- Fuente: `results/classical-pddl-summary.csv` y `results/direct-final-summary.csv`.

## 5. Escalado y fallos

- BFS: mediana por instancia de 0,003 s, 0,051 s, 2,50 s y 21,24 s para 2, 4, 6 y 7 paquetes.
- Nivel 7: tiempo medio 20,58 s, intervalo del 95 % [19,60 s, 21,48 s]. Fuente: `results/classical-pddl-scaling.csv`.
- En 220 de 299 ejecuciones directas inválidas, el primer fallo fue cargar cuando el camión estaba en otra ubicación. Dos salidas fueron truncadas.
- La evaluación registra el primer fallo. El híbrido y su taxonomía están pendientes.
- [Validez por nivel](fig/01-validity.png) y [tiempos individuales](fig/04-timing.png). Los tiempos miden trabajos distintos.

## 6. Limitaciones y trabajo pendiente

- Los resultados dependen del conjunto, el modelo, el prompt y la máquina.
- Falta la evaluación del híbrido y una ablación que mida el aporte de sus componentes.
- Falta completar el cuadro comparativo y las figuras con el híbrido. Las figuras actuales están en `fig/`.

## 7. Recomendación

Pendiente: comparar los tres enfoques y la ablación antes de recomendar uno para despliegue y definir su supervisión.
