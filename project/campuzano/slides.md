---
marp: true
paginate: true
---

# Escaleras de palabras: BFS vs. LLM vs. híbrido

Felipe Campuzano · CMP-4004 · Capstone

`cold → cord → card → ward → warm`

<!-- 30 s. Una letra por paso; cada palabra debe existir. -->

---

## El problema

- Cambiar **una letra por paso**; cada palabra debe estar en el diccionario.
- **Correcto** = lo decide un verificador de 15 líneas, sin LLM.
- **Dificultad** = distancia óptima: 2, 3, 4, 6 pasos.
- **100 instancias** (25 por nivel), 3 semillas, IC 95 % por *bootstrap*.
- Parece un juego de lenguaje, pero es **búsqueda en un grafo**.

<!-- 45 s. Por eso es buen duelo: terreno aparentemente favorable al LLM. -->

---

## Los tres brazos

| Brazo | Qué hace | Garantía |
|---|---|---|
| **BFS** | Busca en el grafo de palabras | Camino mínimo (si el diccionario es correcto) |
| **LLM solo** | `qwen2.5:3b` escribe la escalera | Ninguna |
| **Híbrido** | El código da jugadas legales; el LLM elige | Todo éxito es válido |

**Ablación:** el híbrido sin LLM → elige al **azar** o por **Hamming** (menos letras distintas a la meta).

<!-- 1 min. Recalcar: en el híbrido el código hace todo lo verificable. -->

---

## Resultado principal

![w:780](fig/1_exito.png)

BFS 100 % · Hamming 81 % · **Híbrido 34 %** · Azar 15 % · LLM solo 3 %

<!-- 1 min. El LLM solo falla incluso con 2 pasos (8 %). -->

---

## Ablación: ¿cuánto vale el LLM?

![w:520](fig/5_ablacion.png)

- vs. azar: **+19 pp** [12, 27] → el LLM sí guía
- vs. Hamming: **−47 pp** [−55, −39] → una línea de código le gana, con 0 tokens

<!-- 1 min. El valor del híbrido viene del andamiaje clásico. -->

---

## Cómo falla cada uno

![w:720](fig/4_fallos.png)

- **LLM solo:** saltos ilegales y palabras inventadas, con total seguridad (`burp → burr → furp → fury`).
- **Híbrido:** se queda sin presupuesto; el **53 %** de sus elecciones se rechazó, casi siempre por **repetir la palabra actual**.
- Silencioso para todos: **errores del diccionario**.

<!-- 1 min 15 s. -->

---

## Costo

| | BFS | LLM solo | Híbrido |
|---|---|---|---|
| Latencia mediana | 0,03 s | 5,8 s | 17,7 s |
| Tokens / instancia | 0 | 97 | 883 |
| Respuestas distintas (3 semillas) | 1 | 2,6 | 1,9 |

<!-- 30 s. -->

---

## Dónde pudimos ser injustos

- Modelo de **3B** en CPU; uno de frontera rendiría más.
- Las respuestas inválidas **gastan pasos** del híbrido.
- Solo **2 prompts** probados.
- BFS y verificador usan el **mismo diccionario**; el LLM no lo ve.

<!-- 1 min. -->

---

## Recomendación

**Se despliega BFS**: 100 % correcto, óptimo, milisegundos, determinista.

- Monitorear consultas sin camino → huecos del diccionario.
- El LLM tendría sentido como **front-end** de lenguaje natural, no como motor.

> Para problemas con estructura formal, el LLM es el motor equivocado y el *front-end* correcto.

<!-- 1 min. Cerrar con la tesis del curso. -->
