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
- Entre los planes aceptados del híbrido, 146/152 fueron óptimos: 96,05 % [91,39 %, 99,37 %], bootstrap por instancia al 95 %. En la semilla 1 se declaró capacidad 3 en 38 primeras traducciones, frente a 12 en cada otra semilla.
- Las semillas usan las mismas instancias: no son 300 instancias independientes.
- Fuente: `results/classical-pddl-summary.csv`, `results/direct-final-summary.csv` y `results/hybrid-summary.csv`.

## 5. Escalado y fallos

- BFS: mediana por instancia de 0,003 s, 0,051 s, 2,50 s y 21,24 s para 2, 4, 6 y 7 paquetes.
- Nivel 7: tiempo medio 20,58 s, intervalo del 95 % [19,60 s, 21,48 s]. Fuente: `results/classical-pddl-scaling.csv`.
- En 220 de 299 ejecuciones directas inválidas, el primer fallo fue cargar cuando el camión estaba en otra ubicación. Dos salidas fueron truncadas.
- Híbrido por nivel: 78,7 % [65,3, 89,3], 48,0 % [34,7, 62,7], 40,0 % [26,7, 53,3] y 36,0 % [22,7, 49,3]. Intervalos bootstrap del 95 % por instancia.
- Fallos del híbrido: todos son abstenciones detectables. PDDL ilegible (72), plan rechazado por el verificador (68), sin plan (5), tiempo agotado (3). [Figura](fig/hybrid-analysis-v2/07-hybrid-failures.png).
- [Validez por nivel](fig/official-three-arm-v2/01-validity.png), [diferencia pareada](fig/official-three-arm-v2/02-paired-difference.png), [tiempos](fig/official-three-arm-v2/04-timing.png) y [longitud relativa](fig/official-three-arm-v2/05-plan-length.png) comparan los tres métodos. Los tiempos miden trabajos distintos. [Fallos directos](fig/official-three-arm-v2/03-direct-failures.png).

## 6. Ablación del híbrido

| Variante | Válidos | Entregados pero inválidos |
|---|---:|---:|
| Completo | 152/300: 50,7 % [43,0, 58,0] | 0 |
| Sin reparación | 137/300: 45,7 % [38,0, 53,0] | 0 |
| Sin verificador | 150/300: 50,0 % [42,7, 57,3] | **85/300: 28,3 % [22,0, 35,0]** |
| LLM directo | 1/300: 0,3 % [0,0, 1,0] | 297/300: 99,0 % [97,7, 100,0] |

- Intervalos bootstrap del 95 % por instancia, con las tres semillas agrupadas.
- La diferencia híbrido-directo es +50,3 puntos [43,0, 57,7]. No aísla BFS: también cambian el prompt, la salida y la reparación.
- La reparación suma +5,0 puntos [2,7, 7,7]. Sin verificador se habrían entregado 85 planes incorrectos.
- [Figura de la ablación](fig/hybrid-analysis-v2/06-hybrid-ablation.png) y [errores de traducción](fig/hybrid-analysis-v2/08-translation-errors.png).

## 6b. Limitaciones

- Los resultados dependen del conjunto, el modelo, el prompt y la máquina. El híbrido se ejecutó en otro equipo que el directo y el clásico: no se deben comparar sus tiempos directamente.
- El híbrido tuvo reparación y un prompt con ejemplo; el directo, no.
- Las descripciones se generan del JSON y no representan necesariamente textos logísticos reales.

## 7. Recomendación

- **Recomendación:** usar BFS con verificación independiente para entradas estructuradas, con límite de tiempo y revisión humana de las abstenciones. Obtuvo 100/100 por semilla; su optimalidad depende de que termine y el modelo sea fiel.
- Reservar el híbrido para pruebas supervisadas con texto: 152/300 planes válidos. El directo obtuvo 1/300.
- **Supervisión:** registrar versiones, planes, veredictos, tiempos y causas de abstención; revisar tasas y una muestra de planes aceptados.
- **Qué cambiaría la decisión:** resultados independientes con textos reales y el mismo equipo, mayor cobertura verificada del híbrido o tiempos inaceptables del clásico en instancias mayores.

## 8. Tres meses más

- **Mes 1:** reproducir en el mismo equipo y ampliar pruebas de traducción y verificación.
- **Mes 2:** evaluar textos reales e instancias mayores con presupuestos comparables e intervalos por instancia.
- **Mes 3:** probar búsquedas y reparación alternativas; revisar errores con expertos y considerar un piloto supervisado según los resultados.
