# Capstone: escaleras de palabras resueltas de tres formas

**Proyecto hecho por:** Felipe Campuzano y Giuliana Auqui · Uso de IA documentado en `AI_LOG.md` · Cifras de `results/summary.md`

## 1. Problema y motivación

Una escalera de palabras transforma una palabra en otra cambiando **una letra por paso**, con la condición de que cada palabra intermedia exista (`cold → cord → card → ward → warm`). Se usaron palabras inglesas de cuatro letras.

El problema cumple las cuatro propiedades que pide el enunciado:

- **Corrección verificable sin LLM.** Un verificador de 15 líneas (`check` en `code/ladder.py`) comprueba que el camino empiece en la palabra inicial, que cada palabra esté en el diccionario, que cada paso cambie exactamente una letra y que termine en la meta.
- **Dificultad ajustable.** Se controla con la distancia óptima entre inicio y meta: 2, 3, 4 o 6 pasos.
- **Instancias generables.** Se generaron 100 para el benchmark y 12 aparte para elegir el prompt.
- **Corre en una laptop** sin GPU ni API de pago.

Merece tres implementaciones porque parece un juego de lenguaje, terreno donde un LLM debería brillar, pero en realidad es búsqueda en un grafo. Eso permite medir si el LLM sirve como motor, como guía o para nada.

## 2. Enfoque clásico: BFS

`bfs` en `code/ladder.py` recorre el grafo implícito: cada palabra es un nodo y dos palabras están conectadas si difieren en una letra. Los vecinos se generan probando las 26 letras en cada posición.

**Garantía.** BFS es completo y devuelve un camino de **longitud mínima**, siempre que todas las aristas cuesten lo mismo; aquí cada paso cuesta 1. Si no existe camino, lo reporta.

**Condición de la que depende.** La garantía es relativa al diccionario `data/words4.txt`, que tiene 2 159 palabras. Si una palabra real no está en esa lista, BFS no la usará y el camino "óptimo" podría no ser el más corto en el idioma real.

## 3. Enfoque LLM

- **Backend:** Ollama con `qwen2.5:3b` (3 000 millones de parámetros, cuantizado), en CPU con descarga parcial a la GPU integrada.
- **Parámetros:** temperatura 0,7 y semillas 1, 2 y 3.
- **Pedido:** la escalera completa en una sola respuesta, con palabras separadas por `->`.
- **Lectura de la respuesta:** se toma la primera línea con flecha y se extraen las palabras de cuatro letras.

**Prompts probados** (`results/dev_prompts.csv`, 12 instancias de desarrollo, disjuntas del benchmark):

| Prompt | Éxito en desarrollo |
|---|---|
| *Zero-shot* con las reglas | 0/12 |
| *Few-shot* con dos ejemplos resueltos | 0/12 |

Como ambos fallaron igual, se usó el *zero-shot* en el benchmark. En el *few-shot* el modelo copió el estilo de los ejemplos pero siguió inventando palabras.

**Descartado por tiempo:** *chain-of-thought* (multiplica los tokens en CPU) y un modelo más grande (ver §8).

## 4. Arquitectura híbrida

```
           ┌────────────── código (garantías) ──────────────┐
palabra →  │ vecinos legales no visitados  →  ¿meta está?  ──┼─ sí → fin
actual     │            │ no                                │
           │            ▼                                   │
           │   LLM elige UNA palabra de la lista            │
           │            ▼                                   │
           │   ¿está en la lista? sí → avanzar              │
           │                     no → rechazar (gasta paso) │
           └──────────── máx. 12 pasos ─────────────────────┘
```

**Dónde se corta el trabajo.** Todo lo que se puede verificar lo hace el código: generar jugadas legales, detectar la meta y rechazar respuestas inválidas. El LLM solo decide **hacia dónde ir**, que es la parte que parece requerir "intuición" sobre palabras.

**Por qué ahí.** Así el híbrido nunca devuelve un camino inválido: si termina con `ok`, el camino es correcto por construcción. Lo que no garantiza es que encuentre un camino, ni que sea el más corto. Es el patrón "LLM propone, verificador rechaza" de la semana 9.

**Presupuesto.** Se fijó en 12 pasos para todas las instancias, sin depender de la distancia real. Cada respuesta inválida del LLM consume un paso.

## 5. Diseño experimental

| Elemento | Valor |
|---|---|
| Instancias | 100: 25 por distancia óptima 2, 3, 4 y 6, generadas por capas de BFS (semilla 4004) |
| Brazos | BFS, LLM solo, híbrido y dos ablaciones |
| Semillas | 3 por brazo estocástico; 1 corrida para BFS, que es determinista |
| Corridas | 1 300 en `results/runs.csv`; 3 016 llamadas al LLM, 2,44 h de cómputo |
| Métricas | éxito (`check == ok`), óptimo (éxito y largo = distancia), latencia, tokens, llamadas, respuestas distintas |
| Error | IC 95 % por *bootstrap* sobre instancias (5 000 remuestreos), tras promediar las semillas |

**Ablación.** Se quitó el LLM del híbrido y se mantuvo todo lo demás: la misma lista de jugadas, la misma detección de meta y el mismo presupuesto. Hubo dos reemplazos:

- **Azar:** elige una jugada legal cualquiera. Mide cuánto aporta el LLM frente a no tener guía.
- **Hamming:** elige la jugada con menos letras distintas a la meta. Mide si el LLM supera una heurística de una línea.

## 6. Resultados

### Duel Scorecard

| Eje | Clásico (BFS) | LLM solo | Híbrido | Evidencia |
|---|---|---|---|---|
| Corrección | 100 % [100, 100] | 3,0 % [1,0, 5,7] | 34,0 % [25,3, 43,0] | `results/runs.csv` |
| Óptimo | 100 % | 2,7 % | 19,3 % | `results/summary.md` |
| Garantía | Camino mínimo si el diccionario es correcto | Ninguna | Todo `ok` es válido; no garantiza encontrar ni optimalidad | §2, §4 |
| Costo | 0 tokens; ms de CPU | 97 tokens/instancia | 883 tokens, 8,9 llamadas/instancia | `summary.md` |
| Latencia (mediana / p95) | 0,028 s / 0,29 s | 5,8 s / 42,6 s | 17,7 s / 44,4 s | `fig/6_latencia_cajas.png` |
| Reproducibilidad | 1 respuesta | 2,58 respuestas distintas en 3 semillas; con la **misma** semilla, 1,88 distintas en 5 repeticiones sin caché (8 instancias) | 1,92 entre semillas | `summary.md`, `results/repro.csv` |
| Escalado | plano | 8 % → 0 % desde d = 4 | 83 % → 0 % en d = 6 | `fig/1_exito.png` |
| Interpretabilidad | camino + prueba de optimalidad | solo texto | camino verificable paso a paso | — |
| Modo de fallo | ninguno observado | equivocado pero seguro de sí | se queda sin presupuesto | `fig/4_fallos.png` |

### Escalado (`fig/1_exito.png`, `fig/2_optimo.png`)

| Brazo | d = 2 | d = 3 | d = 4 | d = 6 |
|---|---|---|---|---|
| BFS | 100 % | 100 % | 100 % | 100 % |
| Sin LLM: Hamming | 100 % | 100 % | 92 % | 32 % |
| Híbrido | 83 % | 39 % | 15 % | 0 % |
| Sin LLM: azar | 36 % | 19 % | 4 % | 0 % |
| LLM solo | 8 % | 4 % | 0 % | 0 % |

El LLM solo muestra el "precipicio" que predice el curso, pero empieza ya en el fondo: incluso con dos pasos falla el 92 % de las veces.

### Ablación (`fig/5_ablacion.png`, diferencias pareadas de éxito)

| Comparación | Diferencia |
|---|---|
| Híbrido vs. azar | **+19,3 pp** [12,0, 27,0] |
| Híbrido vs. Hamming | **−47,0 pp** [−55,3, −39,0] |
| Híbrido vs. LLM solo | +31,0 pp [22,3, 39,7] |

**Lectura.**
- El LLM no es decorativo: guía mejor que el azar, y el intervalo no toca cero.
- Pero una heurística de una línea, contar letras distintas a la meta, lo supera por 47 puntos sin gastar un solo token.
- La mayor parte del valor del híbrido viene del **andamiaje clásico**: comparado con el LLM solo, mejora 31 puntos solo por restringir las opciones a jugadas legales.

## 7. Análisis de fallos

Taxonomía en `fig/4_fallos.png`, siguiendo el formato del Duel 2.

**LLM solo** (291 de 300 corridas fallaron):

| Tipo | Corridas | Ejemplo |
|---|---|---|
| Salto ilegal (cambia más de una letra) | 207 | `tyke peek peal …` |
| Palabra inexistente | 67 | `burp burr furp fury` |
| Inicio incorrecto | 11 | `hogs hogs hogs holy` |
| Formato (menos de dos palabras) | 4 | `nose` |
| No llega a la meta | 2 | `prig prim` |

El modelo no entiende la restricción de una letra: produce palabras del mismo campo o con la misma rima. Es un fallo **"equivocado pero seguro de sí"**: la respuesta tiene formato perfecto y nunca expresa duda.

**Híbrido** (198 de 300 fallaron):

| Tipo | Corridas |
|---|---|
| Sin presupuesto | 197 |
| Callejón sin salida | 1 |

- La causa principal es que **1 419 de 2 667 respuestas (53 %) quedaron fuera de la lista** y se rechazaron.
- Al revisar la caché, la mayoría de los rechazos eran el modelo **repitiendo la palabra actual** en vez de elegir una opción.
- Cada rechazo gasta uno de los 12 pasos, y por eso con distancia 6 el éxito cae a 0.
- Este fallo es **ruidoso y detectable**: el sistema sabe que no encontró camino.

**Ablaciones:** Hamming falla por mínimos locales (49 sin presupuesto, 8 callejones). Ejemplo: `herb → hero → zero`, donde se acerca letra a letra y queda atrapado.

**BFS:** no tuvo fallos.

**Fallos silenciosamente indetectables:**
- En el LLM solo, **ninguno** en este diseño, porque toda respuesta pasa por el verificador. Sin verificador, sus 291 fallos llegarían al usuario como respuestas correctas en apariencia.
- El único fallo silencioso posible es compartido por los tres brazos: **errores del diccionario**. Si `words4.txt` incluye una palabra que no debería (abreviaturas, nombres propios en minúscula) o le falta una común, BFS y el verificador la aceptan o rechazan igual, sin aviso.

## 8. Dónde podemos haber sido injustos

- **Modelo pequeño.** Se usó `qwen2.5:3b` porque es el backend que fija el curso para una laptop. Un modelo de frontera probablemente aciertaría bastantes escaleras cortas. No se puede saber sin ejecutarlo, y el resultado no debe generalizarse a "los LLM no saben hacer escaleras".
- **El presupuesto castiga al híbrido.** Las respuestas inválidas consumen pasos. Con reintentos gratuitos, o quitando la palabra actual de la lista que ve el modelo (su error más frecuente), el híbrido probablemente mejoraría. Se fijó el diseño antes del benchmark y no se modificó después de ver resultados.
- **Prompt poco iterado.** Solo se probaron dos prompts en 12 instancias. A BFS no hubo que ajustarle nada. No se probó *chain-of-thought* por costo de tiempo en CPU.
- **El diccionario favorece al clásico.** BFS y el verificador usan la misma lista; el LLM no la conoce. Algunas palabras que el LLM llamó reales y el verificador rechazó podrían existir en inglés pero no en la lista de Hunspell filtrada.
- **El LLM no ve el diccionario, el híbrido sí ve un fragmento.** Las ablaciones tienen exactamente la misma información que el híbrido, así que la comparación de la ablación sí es justa.
- **Latencias dependientes del hardware.** Una laptop de 4 núcleos con GPU integrada. En una GPU dedicada la latencia del LLM bajaría 5–10× sin cambiar la corrección.
- **Instancias aleatorias.** Inicio y meta se sortean uniformemente en el diccionario, con muchas palabras raras (`tyke`, `prig`), que pueden perjudicar más al LLM que a una persona.

## 9. Recomendación de despliegue

**Se despliega BFS.**
- Tiene 100 % de éxito, 100 % de caminos óptimos y una garantía demostrable.
- Responde en milisegundos sin costo, y es determinista.
- No hay métrica en que el LLM o el híbrido le ganen.

**Monitoreo.**
- Registrar las consultas sin camino (BFS devuelve `None`) para detectar huecos en el diccionario.
- Validar periódicamente el diccionario contra una fuente externa, porque es la única condición de la que depende la garantía.

**Qué cambiaría la recomendación.**
- Si el problema llegara en lenguaje natural ("de una palabra fría a una cálida"), el LLM tendría un papel real como *front-end* que traduce a inicio y meta, con BFS como motor. Es el patrón del curso.
- Si el grafo fuera tan grande que BFS no cupiera en memoria, un A* con la distancia de Hamming como heurística sería el siguiente paso, no un LLM. La ablación muestra que Hamming ya resuelve el 81 % de los casos de forma voraz.

## 10. Con tres meses más

- Repetir con modelos de 7B, 14B y uno de frontera para trazar éxito contra tamaño del modelo.
- Rediseñar el híbrido: excluir la palabra actual, permitir reintentos y dar al LLM la distancia de Hamming de cada opción, para medir si combina la heurística con su conocimiento.
- Agregar A* con Hamming (admisible: cada paso cambia una letra) y comparar nodos expandidos contra BFS.
- Pasar a palabras de 5 y 6 letras y a español, donde el grafo es más disperso.
- Un *front-end* en lenguaje natural evaluado con instancias escritas por personas.
