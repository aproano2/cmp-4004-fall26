---
marp: true
paginate: true
---
# ¿Puede un LLM mejorar Minimax en Nim?
CMP 4004 · Martín Cevallos y Karen Villavicencio

**Resultado:** el clásico conserva optimalidad y evita el costo de inferencia.

<!-- 0:00–0:40. Presentar hipótesis, sin anticipar que todo híbrido falla. -->
---
## Problema y corrección
- Tres pilas; retirar 1–3 fichas de una sola pila.
- Gana quien retira la última ficha.
- Verificador independiente por programación dinámica.
- 125 estados de prueba: coincidencia con Minimax.

<!-- 0:40–1:25. Ejemplo (0,0,6): retirar 2 es óptimo. -->
---
## Tres enfoques
- Clásico: Negamax + alfa-beta, orden fijo.
- LLM puro: Qwen2.5:3b propone jugada JSON.
- Híbrido: LLM ordena raíz → valida permutación → Minimax.
- Orden inválido → respaldo fijo.

<!-- 1:25–2:15. Explicar garantía de búsqueda completa y por qué el LLM no decide en el híbrido. -->
---
## Benchmark reproducible
100 posiciones · 4 niveles · 3 semillas · 900 corridas

| Fichas | Ganadoras | Perdedoras |
|---|---:|---:|
| 6–8 | 17 | 8 |
| 9–11 | 19 | 6 |
| 12–14 | 14 | 11 |
| 15–17 | 24 | 1 |

IC 95 %: bootstrap por posición (2.000 réplicas).

<!-- 2:15–3:00. Mencionar caché de 600 consultas nuevas y piloto separado. -->
---
## Duel Scorecard
| Métrica | Clásico | LLM | Híbrido |
|---|---:|---:|---:|
| Optimalidad % | 100 | 49,33 | 100 |
| IC 95 % | [100;100] | [40;58,33] | [100;100] |
| Tiempo s | 0,045 | 1,843 | 5,138 |
| IC 95 % | [0,029;0,063] | [1,788;1,895] | [4,946;5,332] |

![w:650](fig/01_optimalidad.png)

<!-- 3:00–3:55. En ganadoras: LLM 34,68 % [24,32;45,05]. -->
---
## Escalamiento y latencia
![w:540](fig/02_escalamiento_nodos.png) ![w:540](fig/03_tiempo_total.png)

<!-- 3:55–4:55. Ambos árboles crecen; la inferencia domina. Último nivel clásico 0,147 s frente a híbrido 5,565 s; intervalos en gráfico. -->
---
## Ablación: quitar el LLM
![w:650](fig/04_ablacion.png)

Ahorro medio: **−6,34 %** [−13,16;−1,01].
Tiempo adicional: **5,093 s** [4,907;5,281].

<!-- 4:55–5:55. Explicar signo negativo, emparejamiento y que en 0 de 300 fue más rápido el híbrido. -->
---
## Fallos observados
![w:650](fig/05_incidencias.png)

LLM: 137 jugadas subóptimas, 15 ilegales.
Híbrido: 31 órdenes inválidos, respaldo exacto.

<!-- 5:55–6:45. Ejemplo N001 puro: [2,1] es legal pero no óptima; un orden válido puede empeorar poda sin incidencia. -->
---
## Despliegue y limitaciones
**Recomendamos el clásico.**
- Monitorear latencia, nodos y verificación de jugadas.
- Dataset desequilibrado; un modelo, un equipo, raíz solamente.
- No se confirmó dispositivo de inferencia ni se compararon variantes de prompt.
- Futuro: heurísticas sin LLM, transposiciones, nuevos tamaños y evaluación separada.

<!-- 6:45–8:00. Cambiaríamos de recomendación con igual optimalidad y menor tiempo total demostrado en nuevas instancias. Cerrar con el valor de un resultado negativo. -->
