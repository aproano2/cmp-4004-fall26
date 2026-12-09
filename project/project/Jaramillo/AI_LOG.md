# AI_LOG
**Tool:** ChatGPT y Claude


## Sesión 1 — Definición de la comparación experimental

**What I asked:**
“Quiero comparar un método clásico, un LLM y un método híbrido para
resolver Sudoku y Killer Sudoku. ¿Cómo puedo organizar una comparación
justa y qué debería medir?”

**What I got:**
La IA propuso tres enfoques:

1. Un solver clásico que recibe el tablero y sus restricciones
   estructuradas.
2. Un LLM que recibe una descripción en lenguaje natural e intenta
   devolver el tablero resuelto.
3. Un híbrido donde el LLM convierte las pistas en datos estructurados
   y el solver clásico busca la solución.

Claude señaló que las entradas de los tres métodos no eran
equivalentes: el clásico recibiría restricciones estructuradas,
mientras que el LLM y el híbrido tendrían que interpretar texto.

También sugirió medir exactitud, tiempo de ejecución, tokens y tipos
de fallo.

**What I did with it:**
Usé la propuesta como punto de partida para el diseño experimental.

Revisé las entradas de cada enfoque e identifiqué una diferencia:
el clásico recibe restricciones ya estructuradas, mientras que el LLM
y el híbrido deben interpretar una descripción.

Incorporé esta diferencia en la explicación del experimento para no
atribuir toda la diferencia de resultados únicamente a la capacidad
de resolver Sudoku.

Decidí verificar las respuestas de todos los métodos con las mismas
reglas del puzzle original.

**Did I understand it?**
Parcialmente al principio. Pensaba que usar los mismos puzzles hacía
idénticas las condiciones de entrada.

Después de revisar el diseño, pude explicar que el experimento compara
sistemas con tareas de entrada diferentes: el clásico resuelve un
modelo formal y los otros también deben interpretar texto.

Puedo justificar esa diferencia y explicar su efecto en las conclusiones.


## Sesión 2 — Implementación del solver clásico


**What I asked:**
“Ayúdame a implementar un solver CSP para Sudoku. Explícame cómo usar
AC-3, backtracking y la heurística MRV.”

**What I got:**
La IA propuso una implementación con:

- Una variable por celda.
- Un dominio de valores posibles por variable.
- Restricciones de desigualdad entre celdas de una misma fila,
  columna o bloque.
- AC-3 para eliminar valores incompatibles.
- Backtracking para explorar asignaciones cuando la propagación
  no termina de resolver el tablero.
- MRV para elegir una celda con el menor número de valores posibles.

También explicó que ejecutar la propagación durante la búsqueda
corresponde al enfoque MAC.

**What I did with it:**
Leí la implementación antes de incorporarla a `code/solver.py`.

Preparé un Sudoku pequeño de 4 × 4 y seguí manualmente cómo una pista
elimina valores de las celdas relacionadas.

Después revisé un caso en el que una celda todavía tenía varios valores.
Identifiqué dónde se selecciona la siguiente variable, cómo se prueba
un valor y cómo se descarta una rama si aparece un dominio vacío.

Comprobé que las ramas de búsqueda no compartieran cambios de dominios
que debían mantenerse separados.

Ejecuté las pruebas disponibles y revisé los fallos antes de aceptar
la implementación.

**Did I understand it?**
Entiendo la representación del problema, la eliminación de valores y
la selección con MRV.

Puedo explicar que MRV cambia el orden de exploración, pero no garantiza
por sí sola que desaparezca la necesidad de buscar.

También puedo explicar que AC-3 no resuelve necesariamente cualquier
Sudoku: puede dejar dominios con varios valores.

Todavía necesito practicar el seguimiento completo de la cola de AC-3
en un ejemplo con varias propagaciones consecutivas.


## Sesión 3 — Incorporación de las jaulas de Killer Sudoku


**What I asked:**
“¿Cómo agrego al solver una jaula cuyas celdas deben sumar un número
y no pueden repetir dígitos?”

**What I got:**
La IA propuso tratar cada jaula como una restricción que involucra
varias variables.

Explicó que un valor puede conservarse en el dominio de una celda
si existe una combinación compatible de valores para las demás
celdas de la jaula que cumpla la suma y la ausencia de repeticiones.

También sugirió revisar límites de suma para detectar jaulas
imposibles antes de iniciar la búsqueda.

**What I did with it:**
Revisé una jaula de dos celdas con suma 3. Enumeré sus asignaciones
posibles: (1, 2) y (2, 1).

Después revisé una jaula de dos celdas con suma 2. Confirmé que no
podía aceptarse, porque la única combinación positiva sería (1, 1)
y repetiría un dígito.

Usé estos ejemplos para revisar que la implementación comprobara
la suma y la ausencia de repeticiones.

Comprobé además que las restricciones de la jaula se aplicaran junto
con las reglas de fila, columna y bloque.

**Did I understand it?**
Sí para los ejemplos pequeños que revisé.

Puedo explicar por qué comprobar solamente la suma es insuficiente
y por qué las restricciones de una jaula deben combinarse con las
del Sudoku.

No considero que estos ejemplos, por sí solos, demuestren la corrección
de toda la implementación.


## Sesión 4 — Generación y validación de instancias


**What I asked:**
“Ayúdame a generar puzzles de distintos tamaños que tengan una única
solución.”

**What I got:**
La IA propuso comenzar con un tablero completo válido y retirar pistas
de forma progresiva.

Después de retirar una pista, recomendó contar soluciones hasta un
máximo de dos para distinguir entre cero, una y varias soluciones.

También sugirió usar una semilla fija para reproducir la generación.

**What I did with it:**
Revisé el generador y confirmé que una pista solo se retirara
definitivamente cuando el puzzle conservara una única solución.

Comprobé que la solución almacenada satisficiera las restricciones
de cada instancia.

Ejecuté nuevamente la generación con la misma configuración y comparé
los datos producidos.

Revisé la distribución de instancias por nivel y la documenté.

**Did I understand it?**
Sí. Puedo explicar por qué encontrar una solución no demuestra unicidad.

También entiendo por qué basta detener el conteo al encontrar dos:
el objetivo de ese control es distinguir una solución de varias,
no conocer el número total de soluciones.


## Sesión 5 — Diseño y revisión del enfoque híbrido


**What I asked:**
“¿Cómo puedo usar el LLM para interpretar las pistas y dejar la resolución
a un algoritmo clásico? Ayúdame a diseñar verificaciones y reintentos.”

**What I got:**
La IA propuso traducir pistas individuales a JSON, validar sus campos
y construir un modelo para el solver.

Sugirió comprobar coordenadas, valores, sumas de jaulas, cobertura
del tablero y número de soluciones.

También propuso devolver mensajes de error al LLM para que reintentara
la traducción de pistas sospechosas.

**What I did with it:**
Revisé ejemplos de pistas y sus traducciones.

Probé casos con coordenadas fuera del tablero, sumas imposibles,
celdas repetidas y modelos con más de una solución.

Seguí un caso de rechazo para identificar qué comprobación fallaba
y qué información recibía el LLM durante el reintento.

Revisé que la evaluación final comparara la solución con el puzzle
original, además de comprobar el modelo traducido.

**Did I understand it?**
Parcialmente.

Entiendo el flujo general y puedo explicar las verificaciones de
estructura, sumas y unicidad.

También entiendo una limitación importante: un modelo traducido puede
tener una única solución y aun así representar incorrectamente el texto
original. La unicidad no demuestra fidelidad de la traducción.

Todavía necesito revisar con más detalle la búsqueda utilizada para
reparar la cobertura de las jaulas.


## Sesión 6 — Análisis de resultados y gráficos


**What I asked:**
“Ayúdame a resumir los CSV del experimento y a presentar la exactitud,
la latencia y los fallos por método.”

**What I got:**
La IA propuso código para agrupar resultados, calcular proporciones
de aciertos y generar tablas y gráficos.

También explicó que las ejecuciones con distintas semillas de un
mismo puzzle no deben tratarse automáticamente como puzzles
independientes.

**What I did with it:**
Revisé el número de filas y las configuraciones incluidas en cada resumen.

Calculé manualmente una proporción de aciertos y la comparé con la tabla.

Comprobé que no se mezclaran resultados de modelos o variantes
diferentes.

Revisé los títulos, unidades y etiquetas de los gráficos.

Para los intervalos de confianza, revisé que el remuestreo se hiciera
sobre instancias y que las semillas de cada instancia se resumieran
de forma coherente con el método descrito en el informe.

**Did I understand it?**
Entiendo la exactitud y la mediana de latencia, y puedo reproducir
un cálculo pequeño a mano.

Entiendo por qué varias ejecuciones del mismo puzzle están relacionadas.

Todavía no podría implementar el procedimiento completo de bootstrap
sin consultar una referencia. Debo repasarlo antes de defender
esa parte del análisis.