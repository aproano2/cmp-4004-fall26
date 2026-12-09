---
marp: true
paginate: true
---

Presentación en Canva: https://www.canva.com/design/DAHcdHHwuvM/Q9fWhictdxr13Am_48nMxw/edit

# Sudoku: ¿el LLM como motor o como traductor?

Clásico (CSP) vs. LLM vs. híbrido
CMP-4004 · Capstone · Otoño 2026  
Kevin Barrera (00333576) · Juan Pablo Bastidas (00334808) · Ayelén Jaramillo (00335334) · Antonio Muñoz (00330788)



---

## El problema

- Sudoku 4×4, 6×6, 9×9 y **Killer** (jaulas con suma)
- El puzzle llega **escrito en lenguaje natural**: "r3c4 contiene 7", "la cuarta celda de la quinta fila…"
- Se verifica **sin LLM**: filas, columnas, cajas y sumas. Solución única garantizada.
- 120 puzzles · 6 niveles · 3 semillas



---

## Tres brazos

| | Lee el texto | Resuelve |
|---|---|---|
| **Clásico** (semana 6) | — (recibe la grilla) | AC-3 + MAC + MRV |
| **LLM** (qwen2.5 7B, local) | sí | sí, "pensando paso a paso" |
| **Híbrido** | LLM, **una pista a la vez** | CSP + verificador |

Garantía del clásico: **sólido y completo** si el modelo es el puzzle correcto.



---

## El híbrido: el LLM traduce, el solver razona

```
texto → pistas → LLM → JSON → verificador → solver → respuesta
                         ↑          │
                         └─ "esta pista está mal: 3 celdas no suman 4"
```

El verificador revisa: esquema · sumas posibles · jaulas cubren el tablero · **0, 1 o >1 soluciones**
Si falta una celda en una jaula, una **reparación clásica** la completa (solo si queda solución única).



---

## Resultado 1: el LLM solo no resuelve Sudoku

![w:900](fig/01_scaling_accuracy.png)

- **Clásico:** 100 % en todo (solo crece el costo)
- **LLM solo:** 0/360, ni un 4×4
- **Híbrido 7B:** 240/240 en Sudoku clásico · 28/60 Killer 6×6 · 2/60 Killer 9×9 → **75 %**



---

## Resultado 2: ¿qué componente vale?

![w:850](fig/04_ablation.png)

- Sin el ciclo de corrección: Killer 6×6 28 → 17/60 · Sin la reparación clásica: Killer **0/30**
- Traducir el puzzle entero de una vez: 21/90 (falla desde 6×6)
- **Sin LLM (regex):** 120/120 con texto conocido → **0/30** con redacción nueva (el híbrido: 15/15 por nivel clásico)



---

## Cómo falla cada uno

| Brazo | Falla… | ¿Se nota? |
|---|---|---|
| LLM | cambia pistas, repite dígitos | **solo si tienes un verificador** |
| Híbrido | rechazo del verificador | **sí, falla ruidosamente** |
| Híbrido | traducción coherente pero falsa | **no**, pero **0/360** observados |

![w:600](fig/05_failures.png)



---

## Recomendación y honestidad

- **Se despliega el híbrido**, monitoreando rechazos, rondas y una muestra auditada a mano
- **Injusto a favor del clásico:** recibe la grilla ya estructurada
- **Injusto a favor del híbrido:** lo ajustamos 3 veces; el LLM solo, 2 prompts
- El texto es sintético: con texto de personas reales, el regex sería aún peor

> El LLM es un mal **motor** y un buen **traductor**.


