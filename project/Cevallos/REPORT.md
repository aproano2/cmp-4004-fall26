# Informe del proyecto final de CMP 4004

**Martín Cevallos y Karen Villavicencio — Universidad San Francisco de Quito**

## 1. Problema y motivación

Evaluamos si un modelo de lenguaje puede mejorar el orden de exploración de Minimax con poda alfa-beta en una variante de Nim. La hipótesis es que un buen orden permite descartar ramas antes; la pregunta práctica es si el ahorro compensa la inferencia del modelo.

Cada estado contiene tres pilas de fichas. Dos jugadores alternan turnos y retiran entre una y tres fichas de una sola pila. Gana quien retira la última ficha. Una jugada `(pila, cantidad)` usa índices desde cero. El problema ofrece corrección verificable, dificultad regulable por el total de fichas, instancias generables y una implementación de tamaño reducido.

## 2. Enfoque clásico

Implementamos Negamax con poda alfa-beta (`code/minimax.py`). El orden fijo recorre índices de pila y cantidades ascendentes. En un estado terminal el jugador al turno pierde (valor −1). Para un estado no terminal, el valor es el máximo del negativo del valor de sus sucesores. Alfa-beta evita explorar ramas que no pueden mejorar la decisión. El algoritmo conserva la primera jugada en caso de empate.

**Garantía:** la búsqueda completa hasta estados terminales devuelve una jugada óptima bajo juego perfecto, siempre que las transiciones y la poda estén correctamente implementadas. Cada turno reduce las fichas, por lo que la recursión termina. El conteo incluye la raíz, hojas y visitas repetidas a un estado; no hay tabla de transposición.

La comprobación independiente usa programación dinámica: una posición es ganadora si existe una transición hacia una posición perdedora para el oponente. El verificador calcula las transiciones directamente y no consulta al LLM. En las pruebas ejecutadas por Karen, Minimax coincidió con el verificador en las 125 ternas con 0–4 fichas por pila. En posiciones perdedoras, cualquier jugada legal es óptima para el criterio binario de victoria o derrota; no implica que permita ganar.

## 3. Enfoque LLM

Usamos Ollama 0.40.19 con Qwen2.5:3b (3,1 mil millones de parámetros, cuantización Q4_K_M, identificador 357c53fb659c). El modelo recibe las reglas en español, el estado y la lista de jugadas legales. La instrucción final del brazo puro es:

> Elige la mejor jugada legal. Devuelve solo un objeto JSON con la clave "jugada" y un par [pila, cantidad].

El backend solicita formato JSON. Se verifica estructura, tipos y legalidad; una respuesta ilegal se rechaza sin corregirla. El verificador independiente solo califica el resultado.

Durante la preparación se probaron consultas de integración con temperatura cero en `(1,2,4)` y posteriormente se fijó temperatura 0,2 para el benchmark. Según el registro de la primera etapa, tras un timeout se limitó la generación a 256 tokens. No se conservó evidencia de una comparación controlada de versiones de prompt; no afirmamos haber optimizado su redacción ni haber descartado variantes sobre una base estadística. Los prompts exactos, respuestas y parámetros de las consultas principales están en `.llm_cache/benchmark/`.

## 4. Arquitectura híbrida

El LLM recibe las mismas reglas y jugadas, pero se le pide: «Ordena TODAS las jugadas legales de mejor a peor, cada una exactamente una vez. Devuelve solo un objeto JSON con la clave "orden" y una lista de pares.»

```mermaid
flowchart TD
    A[Estado de Nim] --> B[Enumerar jugadas legales]
    B --> C[LLM propone orden de raíz]
    C --> D{Permutación completa y válida?}
    D -->|Sí| E[Minimax con orden propuesto]
    D -->|No| F[Minimax con orden fijo]
    E --> G[Jugada óptima]
    F --> G
    G --> H[Verificador independiente: evaluación]
```

El modelo solo modifica el orden en la raíz; los niveles internos conservan el orden fijo. Ante errores, omisiones, duplicados o jugadas inventadas se descarta el orden entero (a diferencia de la propuesta inicial, que contemplaba añadir las omitidas). Así el LLM propone una heurística, mientras el algoritmo exacto conserva la decisión y su garantía. La ablación elimina la consulta y utiliza el orden fijo, equivalente al brazo clásico.

## 5. Diseño experimental

El generador `code/generar_posiciones.py` muestrea sin reemplazo con semilla 42, usando ternas ordenadas no decrecientes para eliminar permutaciones equivalentes. Se permiten pilas vacías. Cada instancia tiene al menos una ficha.

| Nivel | Fichas | Instancias | Ganadoras | Perdedoras |
|---|---|---:|---:|---:|
| Fácil | 6–8 | 25 | 17 | 8 |
| Medio | 9–11 | 25 | 19 | 6 |
| Difícil | 12–14 | 25 | 14 | 11 |
| Muy difícil | 15–17 | 25 | 24 | 1 |
| Total | | 100 | 74 | 26 |

Los tres brazos resolvieron las mismas posiciones con semillas 0, 1 y 2: 900 filas y 300 comparaciones emparejadas. Se repitió también el clásico determinista para medir su latencia. El piloto de cuatro posiciones y una semilla quedó fuera del análisis final. Las 600 consultas principales fueron nuevas, sin caché, y se conservaron sus registros. El orden de los brazos se mezcla de forma reproducible.

Medimos optimalidad global y condicionada a posiciones ganadoras, incidencias, nodos, segundos de búsqueda y consulta. El tiempo total es búsqueda más consulta (cuando corresponde); no incluye la calificación independiente ni todo el costo de procesamiento y escritura. Los nodos del LLM puro no son comparables y se registran como no aplicables.

Se promedian las semillas dentro de cada posición y se aplican 2.000 remuestreos bootstrap de posiciones con reemplazo (semilla 4004); los percentiles 2,5 y 97,5 definen los IC del 95 %. En las diferencias se preserva el emparejamiento. Los intervalos degenerados en 0 o 100 reflejan ausencia de variación observada, no certeza universal. Los intervalos globales no estratifican el remuestreo por nivel.

Equipo: ASUS Vivobook, Intel Core i7-1255U, 10 núcleos/12 hilos, aproximadamente 16 GB RAM, Windows 11 Home, Python 3.11.9. Ollama es local, sin API de pago. No se registró `ollama ps` durante la corrida ni se forzó explícitamente `num_gpu=0`; por tanto no podemos certificar que la inferencia medida haya usado exclusivamente CPU. El equipo informa gráficos integrados Intel Iris Xe.

## 6. Resultados

### Duel Scorecard

| Eje | Clásico | LLM puro | Híbrido | Evidencia |
|---|---|---|---|---|
| Corrección | 300/300 | 148/300 | 300/300 | `results/corridas.csv` y resumen de optimalidad abajo |
| Garantía | Jugada óptima si la búsqueda se completa con reglas y poda correctas | La validación asegura legalidad si se acepta una jugada. La optimalidad depende de la propuesta | Misma garantía que el clásico porque el orden de la raíz solo cambia la exploración | Secciones 2–4 y `code/minimax.py` |
| Costo | 28.506 nodos medios | Consulta al modelo. No se midieron tokens | 30.210 nodos medios más la consulta | `results/resumen.csv` e IC en la tabla de resultados |
| Latencia total, mediana / p95 (s) | 0,0054 [0,0023;0,0120] / 0,1992 [0,1498;0,3608] | 1,772 [1,761;1,783] / 2,759 [2,693;2,812] | 5,049 [4,788;5,266] / 7,146 [6,774;7,637] | `results/scorecard.csv` |
| Reproducibilidad entre semillas | Salida estable en 100 % [100;100] de las posiciones | 82 % [75;89] | 90 % [84;96] | `results/scorecard.csv` |
| Escalamiento | Los nodos crecen con el nivel | La optimalidad varía sin caída monotónica | Los nodos crecen y la latencia total está dominada por la consulta | Figuras 01–03 y `results/resumen.csv` |
| Interpretabilidad | Se puede verificar la jugada contra el valor de sus sucesores | El JSON permite verificar legalidad. La optimalidad requiere un verificador externo | Se puede inspeccionar el orden propuesto y verificar la decisión de Minimax | `data/referencias.csv`, `code/verificador.py` y respuestas originales |
| Modo de fallo | Sin discrepancias de valor o jugada en el benchmark | Jugadas ilegales y jugadas legales subóptimas | Órdenes inválidos y órdenes válidos que aumentan los nodos | Sección 7, figura 05 y `results/corridas.csv` |

La mediana y el p95 se calculan sobre las 300 ejecuciones por enfoque. Para sus IC del 95 % se remuestrean 2.000 conjuntos de posiciones y se mantienen juntas las tres observaciones de cada posición. La estabilidad mide si las tres semillas dieron la misma salida final en cada posición, contando la ausencia de jugada como una salida. Usamos las tres semillas del benchmark, frente a las cinco repeticiones del protocolo del Scorecard. Esta medida describe la variación entre semillas, mientras que la repetición con las 600 consultas archivadas reprodujo las 900 decisiones y sus conteos de nodos sin pedir nuevas inferencias.

### Resultados agregados

Medias e IC del 95 % entre corchetes, calculados a partir de `results/corridas.csv` mediante `code/analizar.py`.

| Métrica | Clásico | LLM puro | Híbrido |
|---|---:|---:|---:|
| Optimalidad (%) | 100 [100;100] | 49,33 [40;58,33] | 100 [100;100] |
| Optimalidad en ganadoras (%) | 100 [100;100] | 34,68 [24,32;45,05] | 100 [100;100] |
| Nodos | 28.506 [17.653;40.583] | N/A | 30.210 [18.486;42.454] |
| Búsqueda (s) | 0,04521 [0,02906;0,06276] | N/A | 0,05168 [0,03252;0,07135] |
| Consulta (s) | N/A | 1,84260 [1,78823;1,89452] | 5,08613 [4,90379;5,27351] |
| Total (s) | 0,04521 [0,02906;0,06276] | 1,84260 [1,78823;1,89452] | 5,13781 [4,94553;5,33205] |

Clásico e híbrido aciertan en las 300 corridas de cada brazo; el LLM puro acierta en 148, de las cuales 77 corresponden a las 222 corridas sobre posiciones ganadoras. En este problema, el clásico logra la misma calidad que el híbrido sin inferencia.

![Optimalidad por nivel](fig/01_optimalidad.png)

El LLM puro no muestra una degradación monotónica con el total de fichas: la optimalidad varía según nivel y composición de estados. Por ello la métrica condicionada a ganadoras es importante.

![Escalamiento](fig/02_escalamiento_nodos.png)

Los nodos crecen pronunciadamente en ambos brazos de búsqueda. En el nivel más difícil, el clásico explora 94.595 nodos [61.465;129.081] y el híbrido 101.055 [66.460;136.264]. No inferimos una tasa asintótica a partir de cuatro niveles.

![Latencia](fig/03_tiempo_total.png)

La inferencia domina el costo del híbrido. Incluso en el nivel más difícil, el clásico tarda 0,147 s [0,100;0,196] y el híbrido 5,565 s [5,142;5,998]. La figura utiliza escala logarítmica.

### Ablación

El ahorro emparejado se define como `100 × (nodos_clásico − nodos_híbrido) / nodos_clásico`. Su media es −6,34 % [−13,16;−1,01], por lo que el orden del LLM empeora la búsqueda en promedio. No es lo mismo que calcular el porcentaje a partir de las dos medias globales.

| Nivel | Ahorro medio (%) | IC 95 % |
|---|---:|---:|
| Fácil | −3,29 | [−8,52;0,86] |
| Medio | −5,90 | [−18,73;3,44] |
| Difícil | −4,61 | [−11,91;0,55] |
| Muy difícil | −11,56 | [−34,80;2,12] |
| Global | −6,34 | [−13,16;−1,01] |

![Ablación](fig/04_ablacion.png)

Los intervalos por nivel incluyen cero; el global queda por debajo de cero bajo el procedimiento de remuestreo utilizado. El híbrido añade 5,093 s [4,907;5,281] en promedio y nunca fue más rápido en tiempo total (0 de 300; bootstrap [0;0] %). En 30 comparaciones redujo nodos, en 226 los mantuvo y en 44 los aumentó (conteos descriptivos). La eliminación del componente LLM mejora la eficiencia global sin pérdida de optimalidad.

## 7. Análisis de fallos

| Brazo y categoría | Casos | Tasa % [IC 95 %] | Detección y consecuencia |
|---|---:|---:|---|
| Clásico: valor incorrecto o jugada subóptima | 0 | 0 [0;0] | Verificador independiente |
| LLM puro: jugada ilegal | 15 | 5 [1,67;9] | Validación de legalidad; sin jugada |
| LLM puro: jugada subóptima | 137 | 45,67 [36,33;55,33] | Legal pero pierde victoria forzada; silencioso sin verificador |
| Híbrido: orden inválido | 31 | 10,33 [5,67;15] | Validación y respaldo fijo. Mantiene optimalidad |
| Híbrido: orden válido con más nodos | 44 | 14,67 [8,33;21,33] | Requiere comparar con el orden fijo. La jugada sigue siendo óptima |
| Híbrido: jugada subóptima o valor incorrecto | 0 | 0 [0;0] | Verificador independiente |

No hubo errores de consulta ni formatos inválidos registrados (0 % [0;0] en ambos brazos LLM). Ejemplos de las respuestas originales:

- **N001, semilla 0, puro:** `(0,0,6)`; devuelve `[2,1]`, legal pero subóptima. La única jugada óptima es `[2,2]`. La legalidad no basta para detectar este fallo.
- **N011, semilla 0, puro:** `(0,3,4)`; devuelve `[0,1]`, intentando retirar de una pila vacía. La validación rechaza la propuesta.
- **N001, semilla 1, híbrido:** el orden contiene pares de cadenas como `["2,1","2,2"]` en lugar de pares de enteros. Se registra `orden_invalido` y Minimax elige `[2,2]` mediante respaldo fijo.
- **N004, semilla 0, híbrido:** el modelo devuelve un orden completo y legal. La búsqueda explora 83 nodos, frente a 75 con orden fijo, y conserva la optimalidad. La validación del orden acepta esta respuesta. La ablación revela el costo adicional.

![Incidencias](fig/05_incidencias.png)

La taxonomía adapta a Nim el enfoque de Duel 2 descrito en el estudio de la semana 8: clasifica los fallos y distingue los que revelan las validaciones de los que requieren referencia externa. La figura 05 muestra las incidencias que registra el programa. El aumento de nodos se detecta mediante la comparación emparejada de la ablación.

## 8. Equidad de la comparación

El problema tiene estructura matemática favorable al método exacto. Los dos brazos LLM reciben las jugadas legales, lo que reduce su trabajo de generación, pero el híbrido debe producir una lista completa y por ello suele generar más tokens que el puro. No se compararon otros modelos ni prompts optimizados. La raíz es el único lugar donde permitimos reordenar; no generalizamos el hallazgo a todos los híbridos.

El total de fichas no determina por sí solo la complejidad: la distribución entre pilas modifica el árbol. El muestreo produce más posiciones ganadoras en el último nivel (24 de 25), de modo que la optimalidad global por nivel mezcla dificultad con composición. No corregimos el dataset después de observar los resultados. El bootstrap describe la variación de las instancias observadas y no cuantifica todas las fuentes de incertidumbre de hardware o modelo.

El orden fijo es una base razonable pero no la mejor solución matemática posible; una estrategia de programación dinámica o una regla basada en residuos módulo cuatro puede resolver esta variante de forma más eficiente. No la usamos como cuarto brazo principal. Las mediciones corresponden a una sola laptop, sin confirmar el dispositivo efectivo de inferencia; tampoco separan explícitamente arranque frío y caliente. Las latencias deben interpretarse en ese contexto.

## 9. Recomendación de despliegue

Recomendamos **Minimax con poda alfa-beta y orden fijo** entre los tres brazos evaluados: igual optimalidad que el híbrido, menor latencia y menor número medio de nodos; además no depende de un servicio de inferencia. No recomendamos el LLM puro para decisiones de juego que requieran garantía de victoria cuando esta existe.

En producción validaríamos el estado y la jugada, registraríamos latencia, nodos y discrepancias frente al verificador, y mantendríamos pruebas de regresión. Si se introduce un límite de tiempo que impida completar la búsqueda, ya no se puede afirmar la garantía original sin una solución exacta de respaldo. Cambiaríamos la recomendación si un híbrido alcanzara igual optimalidad y mostrara una reducción reproducible de tiempo total en datos nuevos, incluyendo el costo de inferencia, con un intervalo emparejado favorable y controles de hardware.

## 10. Trabajo futuro

Con tres meses adicionales compararíamos orden fijo, aleatorio y heurístico sin LLM, una tabla de transposición y el verificador dinámico como solver. Diseñaríamos un conjunto de validación separado y estratificado por tipo de estado; compararíamos prompts y modelos sin ajustar sobre el benchmark final. Ampliaríamos tamaños dentro de límites de tiempo explícitos, registraríamos dispositivo de inferencia, tokens y latencias frías/calientes, y estudiaríamos si el LLM aporta valor en tareas con reglas expresadas en lenguaje natural en vez de estados ya formalizados.
