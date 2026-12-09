# Sudoku y Killer Sudoku: clásico vs. LLM vs. híbrido

CMP-4004 · Capstone · Otoño 2026 · Kevin Barrera (00333576) · Juan Pablo Bastidas (00334808) · Ayelén Jaramillo (00335334) · Antonio Muñoz (00330788)

---

## 1. Problema y motivación

Un Sudoku de n×n (n = 4, 6, 9) pide llenar la grilla para que cada fila, columna y caja tenga
los dígitos 1..n exactamente una vez. El **Killer Sudoku** agrega *jaulas*: grupos de celdas
cuya suma está dada y que no pueden repetir dígitos.

Lo interesante no es resolver Sudoku, que un CSP hace en milisegundos, sino **quién lee el
problema**. En la vida real las restricciones llegan escritas por personas ("las celdas de la
fila 3 col 4 y la cuarta celda de la quinta fila suman 9"). Un solver clásico necesita que
alguien traduzca eso a un modelo formal; un LLM puede leerlo pero no razonar de forma
confiable. Por eso el problema merece tres implementaciones: aísla la pregunta central del
curso, *¿el LLM como motor o como front-end?*

El problema cumple las cuatro propiedades exigidas:

| Propiedad | Cómo se cumple |
|---|---|
| Corrección verificable sin LLM | `sudoku.verify`: forma, rango, pistas respetadas, filas/columnas/cajas sin repetir, sumas de jaulas. Cada instancia además tiene **solución única** (comprobada con el solver). |
| Dificultad ajustable | tamaño de la grilla × celdas vacías; el Killer añade aritmética de jaulas (6 niveles). |
| ≥ 100 instancias | 120 generadas de forma determinista (20 por nivel). |
| Cabe en una laptop | Solver en Python puro; LLM local con Ollama (qwen2.5 7B y 3B), sin API pagada. |

## 2. Enfoque clásico: CSP con AC-3, MAC y MRV

Técnica de la **semana 6** (`notebooks/week-06-csp.ipynb`, `studios/week-06`), implementada
desde cero en `code/solver.py`.

- **Variables:** una por celda. **Dominios:** {1..n}, o el dígito dado.
- **Restricciones:** binarias x ≠ y para cada par de celdas de la misma fila, columna o caja;
  n-arias para cada jaula (dígitos distintos y suma = objetivo).
- **Inferencia:** AC-3 hasta el punto fijo antes de buscar, y de nuevo después de cada
  asignación (MAC, *maintaining arc consistency*). Para jaulas se usa consistencia
  generalizada: un valor sobrevive si existe una completación de la jaula con esa suma.
- **Búsqueda:** backtracking con MRV (variable con menos valores restantes).

**Garantía.** El solver es *sólido y completo*: si el CSP tiene solución, la devuelve y
satisface todas las restricciones; si no la tiene, devuelve `None`. **Condición:** que el CSP
que recibe sea *el* puzzle (modelo fiel). No hay garantía de tiempo: Sudoku generalizado es
NP-completo, así que medimos el costo en nodos de búsqueda.

**Extensiones respecto a la clase:** MAC (AC-3 durante la búsqueda en lugar de forward
checking) y la restricción de jaula. **Ablación del solver:** sin AC-3 (solo forward checking
+ MRV) y sin AC-3 ni MRV, igual que la tabla de ablación del notebook.

## 3. Enfoque LLM

- **Backend:** Ollama local; **modelo principal qwen2.5:7b** (GPU RTX 4060 de 8 GB) y
  **qwen2.5:3b** como comparación de tamaño. Temperatura 0.7, semillas 0, 1 y 2.
- **Entrada:** la descripción del puzzle en lenguaje natural (la misma que recibe el híbrido).
- **Prompts probados** (piloto de 12 puzzles, 2 por nivel):
  - *direct* ("responde solo la grilla"): 0/12 con 3B; casi siempre cambia pistas dadas.
  - *chain-of-thought* ("razona paso a paso y luego FINAL GRID"): 0/12 con 3B y 0/12 con 7B.
  - Nos quedamos con CoT para el benchmark porque es la versión más favorable al LLM.
- **Lectura de la respuesta:** se toma el último bloque de n líneas con n dígitos cada una.
  Si no existe, la respuesta es *malformed*.

## 4. Arquitectura híbrida

```
texto NL ──split determinista──► pistas cortas ──LLM (1 pista)──► JSON {given | cage | other}
                                                                        │
                ┌───────────────── verificador ─────────────────────────┘
                │ 1. esquema + límites de suma de jaula (¿k celdas pueden sumar S?)
                │ 2. las jaulas cubren el tablero exactamente una vez (Killer)
                │ 3. CSP: ¿0, 1 o >1 soluciones?
                ▼
   falla → localiza las pistas sospechosas + mensaje concreto → el LLM re-traduce SOLO esas
   ok    → solver CSP → respuesta (con certificado: el modelo y su solución única)
```

**Dónde partimos el trabajo y por qué.** El LLM hace solo lo que el clásico no puede: leer
lenguaje natural con redacción variable. Todo lo que tiene una respuesta verificable lo hace
código con garantías: partir el texto, revisar el esquema, comprobar el teselado de jaulas,
contar soluciones y resolver.

**Cómo llegamos aquí (prompt engineering documentado):**

| Versión | Idea | Piloto |
|---|---|---|
| v1 | El LLM transcribe el puzzle completo a JSON | 0/12 con 3B, 2/12 con 7B: omite e inventa pistas, mete sumas de jaula en `givens` |
| v2 | Una pista a la vez + few-shot | 5/12 con 3B; 8/12 con 7B (todo el Sudoku clásico, 0 Killer) |
| v3 | + reparación de JSON + localización + mensajes del verificador | ver §6 |

La **localización** usa el solver como instrumento: si el modelo traducido no tiene solución,
se quita una pista a la vez y se marcan como sospechosas las que, al quitarlas, lo vuelven
satisfacible. En Killer, una celda sin jaula delata a las jaulas vecinas, que probablemente
perdieron una celda escrita con ordinales ("la cuarta celda de la primera fila").

## 5. Diseño experimental

- **Instancias:** 120 (`data/instances.jsonl`), generadas quitando pistas de una grilla
  aleatoria mientras la solución siga siendo única.

| Nivel | Tipo | Pistas | Celdas vacías |
|---|---|---|---|
| L1 | 4×4 | 6 | 10 |
| L2 | 6×6 | 14 | 22 |
| L3 | 9×9 | 36 | 45 |
| L4 | 9×9 | 26 | 55 |
| K6 | Killer 6×6 | 4 | 32 |
| K9 | Killer 9×9 | 10 | 71 |

- **Semillas:** 3 para cada brazo estocástico (360 corridas por brazo). El clásico es
  determinista (1 corrida por instancia; se verificó que da siempre la misma respuesta).
- **Métricas:** % correcto (juzgado por `verify`), latencia (mediana y p95), costo (nodos o
  tokens), reproducibilidad (respuestas distintas entre semillas) y tipo de fallo.
- **Barras de error:** IC 95 % por bootstrap sobre instancias (2 000 remuestreos), promediando
  primero las semillas de cada instancia para no tratarlas como independientes.
- **Ablaciones del híbrido:**
  1. sin ciclo de corrección (solo la ronda 1);
  2. sin chequeo de unicidad;
  3. verificador que rechaza pero **no localiza** (re-traduce todo, sin mensaje);
  4. **sin LLM**: un parser con regex escrito para nuestras plantillas, evaluado con el texto
     conocido y con un conjunto de **redacciones nuevas** que el autor del regex no vio
     (30 puzzles × 3 semillas para el híbrido).
- **Comparación de tamaño de modelo:** todo el benchmark del LLM y del híbrido con 3B.
- **Reproducción:** todas las respuestas del LLM quedan en `.llm_cache/`;
  `LLM_BACKEND=replay` regenera cada número sin el modelo (ver `README.md`).

## 6. Resultados

### Duel Scorecard

Modelo qwen2.5:7b; IC 95 % por bootstrap sobre instancias.

| Eje | Clásico | LLM | Híbrido |
|---|---|---|---|
| Correctitud | 120/120 · 100 % [100, 100] | 0/360 · 0 % [0, 0] | 270/360 · 75 % [67, 82] |
| Costo (mediana) | 0 nodos de búsqueda (AC-3 resuelve casi todo) | 1 870 tokens | 7 275 tokens |
| Latencia (mediana / p95) | 0.001 s / 0.03 s | 28.2 s / 41.1 s | 10.9 s / 92.1 s |
| Reproducibilidad (respuestas distintas por instancia, 3 semillas) | 1.00 (determinista) | 1.79 | 0.78 (1 cuando acierta; 0 cuando falla, porque no entrega respuesta) |
| Modo de fallo principal | ninguno observado | *wrong-but-confident* (215/360) | rechazo por jaulas mal teseladas (85/90 fallos) |
| Fallos silenciosos | 0 | 215, solo detectables con nuestro verificador | **0/360** |
| Garantía | sólido y completo (modelo fiel) | ninguna | si el verificador acepta, la respuesta resuelve el modelo traducido, que tiene solución única |

### Escalamiento

![escalamiento](fig/01_scaling_accuracy.png)

| Nivel | Clásico | LLM (CoT) | Híbrido 7B | Híbrido 3B |
|---|---|---|---|---|
| L1 4×4 | 20/20 | 0/60 | 60/60 | 51/60 |
| L2 6×6 | 20/20 | 0/60 | 60/60 | 49/60 |
| L3 9×9 fácil | 20/20 | 0/60 | 60/60 | 29/60 |
| L4 9×9 difícil | 20/20 | 0/60 | 60/60 | 32/60 |
| K6 Killer 6×6 | 20/20 | 0/60 | 28/60 | 1/60 |
| K9 Killer 9×9 | 20/20 | 0/60 | 2/60 | 0/60 |
| **Total** | **100 %** | **0 %** | **75 % (IC 95 %: 67–82)** | **45 %** |

- **El clásico es plano:** 100 % en todo; lo único que crece con la dificultad es el costo
  (nodos de búsqueda, ver Costo).
- **El LLM solo no resuelve ningún puzzle**, ni siquiera 4×4: 0/360 con 7B y 0/360 con 3B. No hay
  "precipicio" porque empieza en el suelo.
- **El híbrido cae tarde y por una razón distinta:** resuelve todo el Sudoku clásico con 7B y se
  cae en Killer, donde la traducción es más difícil (jaulas descritas con ordinales y sumas). Su
  dificultad no la marca el tamaño de la búsqueda, sino lo difícil que es *leer* el puzzle.
- **Tamaño del modelo:** con 3B el híbrido baja de 75 % a 45 %; el traductor importa.

### Ablación

![ablación](fig/04_ablation.png)

| Variante (7B salvo indicación) | Qué se quita | Resultado |
|---|---|---|
| Híbrido completo (*loop*) | — | 270/360 (75 %) |
| *round1* | ciclo de corrección | 257/360: Killer 6×6 baja de 28 a 17/60, Killer 9×9 de 2 a 0 |
| *round1_nouniq* | ciclo + chequeo de unicidad | igual que *round1* |
| *loop_noloc* (10 por nivel Killer × 3 semillas) | localización y mensajes | Killer 6×6 12/30, Killer 9×9 1/30 |
| *loop_norepair* (10 por nivel Killer × 3 semillas) | reparación clásica del teselado | **0/30 y 0/30** |
| *whole* (5 por nivel × 3 semillas) | traducir pista por pista | 21/90: 15/15 en 4×4, 0–4/15 en el resto |
| Regex, texto conocido | el LLM | 120/120 |
| Regex, **texto nuevo** (5 por nivel) | el LLM | **0/30** |
| Híbrido, **texto nuevo** (5 por nivel × 3 semillas) | — | 66/90: 15/15 en cada nivel clásico, 3/15 en cada Killer |
| Híbrido 3B, *round1* vs. *loop* | ciclo de corrección | 124/360 → 162/360 (L3 15 → 29, L4 22 → 32) |

**Lectura.** (1) **El LLM es el componente que generaliza:** el regex es perfecto con nuestras
plantillas y no sirve con redacción nueva; el híbrido mantiene el 100 % en Sudoku clásico con esa
misma redacción. (2) **La reparación clásica es imprescindible en Killer:** sin ella, 0 aciertos;
todos los aciertos Killer pasaron por ella. (3) **El ciclo de corrección vale más cuanto peor es
el traductor:** con 7B solo cambia Killer; con 3B suma 38 puzzles. (4) **El chequeo de unicidad
no cambió ningún resultado en la ronda 1**: los modelos traducidos con varias soluciones fueron
raros; su valor es como señal para el ciclo, no como filtro final. (5) **Partir el texto en pistas
es la decisión de diseño más importante:** traducir el puzzle entero falla desde 6×6.

### Costo

![latencia](fig/02_latency.png) ![nodos](fig/03_classical_nodes.png) ![tokens](fig/07_tokens.png)

| Nivel | Clásico (s, mediana) | LLM (s / tokens, mediana) | Híbrido (s / tokens, mediana) | Híbrido p95 (s) |
|---|---|---|---|---|
| L1 | 0.0001 | 16.3 / 1 029 | 3.0 / 1 966 | 3.2 |
| L2 | 0.0003 | 24.1 / 1 498 | 5.4 / 4 101 | 5.6 |
| L3 | 0.0009 | 29.1 / 1 972 | 11.6 / 9 939 | 12.2 |
| L4 | 0.0015 | 36.8 / 2 262 | 8.5 / 7 270 | 9.4 |
| K6 | 0.0040 | 28.9 / 1 994 | 20.8 / 8 032 | 49.6 |
| K9 | 0.0275 | 40.5 / 3 072 | 81.0 / 28 713 | 109.5 |

- El clásico es **4 a 5 órdenes de magnitud** más rápido, pero recibe la grilla ya estructurada.
- El híbrido gasta **más tokens** que el LLM solo (una llamada por pista; L3 tiene 36 pistas) y
  aun así es más rápido en Sudoku clásico, porque cada respuesta es un JSON corto en vez de un
  razonamiento largo. En Killer el costo se dispara con las rondas de corrección (p95 de 110 s en
  9×9).
- En el solver, la ablación muestra el valor de AC-3: en L4 la mediana pasa de 11 nodos (MAC +
  MRV) a 1 092 sin AC-3 ni MRV (fig. 3).

## 7. Análisis de fallos

![fallos](fig/05_failures.png)

| Brazo | Modo de fallo | ¿Se detecta? |
|---|---|---|
| Clásico | ninguno observado; en el peor caso, tiempo | sí (timeout) |
| LLM | *wrong-but-confident*: cambia pistas, repite dígitos, usa dígitos > n | sí con `verify`, **pero solo porque aquí existe un verificador**; en producción sería silencioso |
| LLM | *malformed*: no entrega una grilla legible | sí |
| Híbrido | rechazo del verificador (0 o >1 soluciones, esquema, teselado) | sí: falla **ruidosamente** |
| Híbrido | *silent wrong parse*: traducción coherente pero distinta del puzzle | **no**: es el único fallo silencioso posible del híbrido; **observado 0/360** (7B) |

**Conteos.** LLM 7B (360 corridas): 203 *changed_given* (reescribe pistas dadas), 145
*malformed* (no entrega una grilla legible) y 12 *unit_violation* (grilla completa con dígitos
repetidos). Híbrido 7B (90 fallos, todos en Killer): 85 *bad_partition* (jaulas que no cubren el tablero
exactamente una vez, ni después de la reparación), 4 JSON sin el esquema correcto tras 5 rondas y
1 modelo sin solución. El error de fondo más común es invertir fila y columna al leer ordinales
("la segunda celda de la quinta fila").

**El hallazgo central del análisis de fallos:** en las 360 corridas del híbrido, **cada vez que el
verificador aceptó un modelo, la respuesta fue correcta** (0 *silent wrong parse*). El LLM solo,
en cambio, se equivoca con confianza en 215 de 360 corridas, y solo lo sabemos porque construimos
un verificador. Una advertencia honesta: 0/360 no prueba que el fallo silencioso sea imposible;
con 270 aceptaciones, la regla del tres da una cota superior de ~1.1 % con 95 % de confianza.

## 8. Dónde pudimos ser injustos

- **El clásico recibe el puzzle ya estructurado** (oráculo de parseo); el LLM y el híbrido
  reciben texto. Es deliberado (aísla "leer" de "resolver"), pero favorece al clásico en la
  comparación de extremo a extremo.
- **El texto es sintético.** Lo generamos con plantillas variadas; texto escrito por personas
  sería más desordenado. El regex logra 100 % en nuestras plantillas y 0 % en las nuevas: el
  valor del LLM depende de qué tan impredecible sea la entrada real.
- **El prompt de reintento menciona los ordinales** ("the second cell of the third row" =
  [3, 2]) porque el piloto mostró ese error. Es un ajuste hecho mirando nuestros datos; el
  conjunto de redacciones nuevas lo controla en parte.
- **Ajustamos más el híbrido que el LLM solo:** tres versiones del híbrido contra dos prompts
  del LLM. Un LLM más grande o un prompt mejor podría resolver algunos 4×4.
- **Tamaño del modelo:** usamos 7B porque cabe en la GPU; el curso sugiere 3B. Reportamos
  ambos. No sabemos qué haría un modelo de frontera sin correrlo.
- **Tiempo humano:** no contamos las horas de escribir el solver ni de afinar prompts.

## 9. Recomendación de despliegue

Se despliega el **híbrido**. No porque acierte siempre (75 %; 47 % en Killer 6×6 y 3 % en
Killer 9×9), sino porque **cuando falla lo dice**: sus 90 fallos fueron rechazos del verificador
y ninguna respuesta aceptada fue incorrecta. El LLM solo no se despliega (0 %, y se equivoca con
confianza). El clásico solo se despliega si la entrada ya llega estructurada; si el formato del
texto fuera fijo, un parser determinista + el clásico sería mejor y gratis, pero el regex cae de
100 % a 0 % con redacción nueva. En producción, los rechazos del híbrido se mandan a una persona
(o al Killer 9×9 se le pide la entrada como grilla). **Monitoreo:** tasa de rechazos del verificador por
tipo, número de rondas y una muestra auditada a mano para estimar el *silent wrong parse*.
**Qué nos haría cambiar de opinión:** que el silent wrong parse auditado supere ~1 % (la cota que nuestros datos permiten), o que la
entrada sea siempre de un formato fijo (entonces un parser determinista basta y es gratis).

## 10. Con tres meses más

- Texto escrito por personas reales (fotos o foros de Sudoku) en lugar de plantillas.
- Doble traducción independiente de cada pista para detectar el *silent wrong parse*.
- Variantes con otras reglas (Sudoku X, desigualdades) que el LLM tenga que convertir en
  restricciones nuevas, no solo en datos.
- Un modelo de frontera vía API como techo de referencia.
