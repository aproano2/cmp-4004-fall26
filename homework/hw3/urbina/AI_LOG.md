# AI Log - HW3

## Parte 1

### Entendimiento del Studio 11 y prueba inicial de PSO

**Tool:** ChatGPT
**What I asked:** Le pedí que me explicara cómo reutilizar `swarm.py` del Studio 11 para adaptarlo al HW3 y cómo armar una prueba básica con PSO.
**What I got:** Me explicó cómo funciona la clase `Budget` para limitar las llamadas a la función objetivo y me mostró un ejemplo corto usando Rastrigin en 2D, semilla 42 y un tope de 120 evaluaciones.
**What I did with it:** Corrí la prueba desde `h3/code` para verificar que el entorno funcionara bien. Confirmé que PSO usó las 120 evaluaciones, registró los 120 valores en la traza y llegó a un costo de 5.519898.
**Did I understand it?** Sí. Entendí que `Budget` lleva la cuenta de cada evaluación y va guardando el mejor costo acumulado en su lista de traza sin tener que hacerlo manualmente dentro de cada algoritmo.

### Limpieza y revisión de `baselines.py` y el runner

**Tool:** ChatGPT
**What I asked:** Le pasé mi implementación de Random Search y Hill Climbing con reinicios junto con el script de pruebas para que limpiara el código, revisara si se comportaban igual que el esquema esperado y me ayudara a corregir un par de errores con el conteo de evaluaciones.
**What I got:** Limpió la estructura de ambos métodos, corrigió el manejo del presupuesto en los reinicios y sugirió usar un `assert` sencillo en `run_continuous.py` para verificar que `used` y el tamaño de `trace` coincidieran con el máximo permitido.
**What I did with it:** Apliqué las correcciones sobre mi código manteniendo nombres claros en español (`actual`, `vecino`, `sin_mejora`). Volví a correr los tres métodos con 120 evaluaciones y verifiqué que ninguno se pasara del límite.
**Did I understand it?** Sí. En Hill Climbing, cada vez que se reinicia desde un punto aleatorio también se consume una evaluación porque hay que calcular el costo de ese nuevo punto inicial.

### Exportación a CSV, gráficas y revisión de resultados

**Tool:** ChatGPT
**What I asked:** Una vez que tenía la lógica de las corridas lista, le pedí ayuda para limpiar el script que exporta los resultados por semilla a CSV y para corregir errores al generar las gráficas de convergencia y la tabla de percentiles.
**What I got:** Me ayudó a estructurar la escritura de `continuous_runs.csv` y `continuous_traces.csv`, además de ajustar el código en Matplotlib para graficar la mediana junto con el rango entre los percentiles 25 y 75 en escala `symlog`.
**What I did with it:** Ejecuté el benchmark completo de 180 corridas (2 funciones, 3 dimensiones, 3 métodos y 10 semillas), revisé que los CSV tuvieran todas las filas esperadas, generé las dos figuras en `fig/` y redacté el análisis preliminar en el reporte.
**Did I understand it?** Sí. Para la tabla resumen se toma únicamente el costo final de cada semilla, mientras que para las curvas de convergencia se calculan la mediana y los cuartiles paso a paso en cada evaluación.

## Parte 2

### Entendimiento de la instrucción y mi parte, en base a Studio 11
**Tool:** Claude
**What I asked:** Le pedí que me explicara cómo reutilizar `swarm.py` del Studio 11 para adaptarlo al HW3 y saber cómo armar una prueba básica con PSO.
**What I got:** Me explicó cómo funciona la clase `Budget` para limitar las llamadas a la función objetivo y me mostró un ejemplo corto usando Rastrigin en 2D, semilla 42 y un tope de 120 evaluaciones.
**What I did with it:** Corrí la prueba desde `h3/code` para verificar que el entorno funcionara bien. Confirmé que PSO usó las 120 evaluaciones, registró los 120 valores en la traza.
**Did I understand it?** Sí. Entendí que `Budget` lleva la cuenta de cada evaluación y va guardando el mejor costo acumulado en su lista de traza sin tener que hacerlo manualmente dentro de cada algoritmo.

### Implementación de SA y TSP

**Tool:** Claude
**What I asked:** Le pedí ayuda para poder redactar bien el codigo en base a lo que tenía. Fui subiendo como yo creía que era el código y pideindo correcciones a medida que avanzaba en la conversación. Implementé los cambios que me pidió en los errores que cometí. Además me ayudó en redacción del reporte.
**What I got:** Comentarios y sugerencias y guía sobre como implemenatr los cambios para poder armar el código de SA y TSP correctamente en base a lo que había escrito en el Studio y cambios que empecé a hacer yo pero que Claude me fue corrigiendo en las partes que estaba mal. Sugerencias para el md de reporte.
**What I did with it:** Implementé las sugerencias en base a la guía que recibí, cambié el código según las sugrencias que me daba al hacer el codigo de manera incorrecta. Me guié en lo que me sugirió Claude para redactar mis ideas para el reporte.
**Did I understand it?** Sí. Entendí todos los cambios que hice dentro del código para adaptarlo a el deber, en base a lo que se tuvo del studio previamente. 

## Parte 3

### Elegir el tema y armar el problema

**Tool:** Claude
**What I asked:** Le pasé la parte 1 de mi compañera y la tabla con los tres temas que teníamos en mente (horarios de tutorías, rutas con A* y combos de cafetería). Le pedí ayuda para convertir el de cafetería en un problema de optimización con niveles de tamaño, para poder comparar un método clásico, el LLM y un híbrido.
**What I got:** Una propuesta de reglas: 1 plato y 1 bebida obligatorios, acompañante y postre opcionales, máximo un producto con cafeína, filtros de vegetariano y sin lácteos, presupuesto y $1 de descuento si el combo tiene los cuatro productos. También me ayudó a escribir el generador de catálogos con 12, 32 y 64 productos usando las mismas semillas de la parte 1.
**What I did with it:** Revisé que los nombres y precios tuvieran sentido para una cafetería de aquí (bolón, humita, morocho, espumilla) y que cada pedido tuviera al menos un combo posible. Mantuve las semillas 20250806–20250815 para que todo el HW use la misma base.
**Did I understand it?** Sí. Lo que más me sirvió fue entender por qué conviene que las reglas interactúen. Si cada regla fuera independiente, cualquier método llegaría fácil al óptimo. En cambio, con la cafeína y el descuento a veces lo mejor es agregar un producto en vez de quitarlo, y ahí se nota quién razona bien y quién no. Aprendí que diseñar la instancia es la mitad del experimento.

### El método clásico: backtracking con ramificación y poda

**Tool:** Claude
**What I asked:** Que me ayudara a implementar el backtracking para encontrar el combo de mayor puntaje y a comprobar que de verdad encuentra el óptimo.
**What I got:** Un backtracking que recorre plato → bebida → acompañante → postre con dos podas: una por puntaje (si ni sumando lo mejor que queda se supera el mejor combo encontrado, esa rama se descarta) y otra por precio (si lo obligatorio que falta ya no cabe en el presupuesto, también se descarta). Además, un test que compara el resultado contra la fuerza bruta.
**What I did with it:** Corrí los tests en mi computadora y pasaron en los 30 pedidos. También agregué una versión que prueba primero los productos con más puntaje, para tener un clásico "afinado" con el cual comparar.
**Did I understand it?** Sí. Aprendí que la poda no cambia la respuesta, solo evita trabajo: el algoritmo sigue siendo exacto porque únicamente descarta ramas que no pueden ganar. También entendí que comparar contra la fuerza bruta es una forma sencilla de demostrar que mi código no se salta soluciones. Contar nodos me pareció mejor medida que el tiempo, porque todo tardaba menos de 3 ms.

### Correr el LLM con Ollama

**Tool:** Claude
**What I asked:** Que armara el prompt para `qwen2.5:3b` y me ayudara a correrlo en mi computadora, reutilizando el cliente de Ollama del HW2.
**What I got:** Un prompt con el catálogo en formato de tabla y las reglas numeradas, y un verificador que revisa cada regla por separado. Para correrlo se usa `python run_cafeteria.py` desde `code/` (con `--prompt v2` para la segunda versión) y después `python plot_cafeteria.py` para la tabla y la gráfica. También me advirtió que el catálogo de 64 productos ocupa unos 2.000 tokens y que Ollama, por defecto, puede recortar el inicio del prompt sin avisar, así que subimos la ventana de contexto a 8192.
**What I did with it:** Corrí los 30 pedidos. Tardó unos 8 minutos, con entre 8 y 20 segundos por pedido según el tamaño. Las respuestas quedaron guardadas en `.llm_cache/`. Comprobé que al volver a correr el script todo salía de la caché, con cero llamadas nuevas al modelo.
**Did I understand it?** Sí. Aprendí que la caché no es solo para ahorrar tiempo: también sirve como evidencia de que los resultados son los que realmente dio el modelo. Y aprendí que un prompt largo puede fallar en silencio si no cabe en la ventana del modelo, algo que no se me había ocurrido revisar.

### Por qué falló el LLM y el prompt v2

**Tool:** Claude
**What I asked:** Que revisara las 30 respuestas para entender por qué el LLM casi nunca llegaba al óptimo.
**What I got:** Me hizo notar que los 30 combos del modelo tenían exactamente dos productos, igual que el ejemplo `["P01", "P02"]` del formato que le pedimos, y que el precio que reportaba nunca coincidía con el real (muchas veces copiaba el 0.00 de la plantilla). Me propuso un prompt v2 sin ese ejemplo, para no culpar al modelo de un sesgo que pusimos nosotras.
**What I did with it:** Lo anoté como limitación en el reporte y corrí el prompt v2 sobre los mismos 30 pedidos. Con el v2 el modelo dejó de elegir dos productos (27 combos de tres y 3 de cuatro), pero empezó a pasarse del presupuesto: 18 de 30 frente a 6 con el v1. Terminó con menos combos válidos (4 contra 8). La primera vez que corrí el v2 en mi computadora el script se cerraba solo; era porque tenía una copia vieja del código sin la opción `--prompt`, y lo revisamos en el log.
**Did I understand it?** Sí, y creo que fue lo más útil de toda la parte. Aprendí que un ejemplo en el prompt no es neutral: un modelo pequeño lo copia casi literalmente. También aprendí que, antes de concluir "el LLM es malo", hay que revisar si el experimento lo trató de forma justa. Y quedó claro por qué un combo de dos productos casi nunca podía ser el óptimo: el descuento del combo completo hacía que los cuatro productos dieran más puntaje dentro del mismo presupuesto.

### El híbrido y la redacción del reporte

**Tool:** Claude
**What I asked:** Que me ayudara a interpretar por qué el híbrido no ahorraba nodos y a redactar la sección con las cifras exactas de los CSV.
**What I got:** Una explicación: el combo del LLM era tan bajo (en promedio el 55% del puntaje óptimo) que no servía como cota, porque el clásico encuentra combos mejores en sus primeras hojas. Una heurística sin LLM, ordenar por puntaje, ayudaba más. También me ayudó a generar la tabla y la gráfica con intervalos de Wilson.
**What I did with it:** Revisé cada cifra del reporte contra `results/cafeteria_runs.csv` y escribí la sección de dónde pudimos ser injustos y qué no permite afirmar la evidencia.
**Did I understand it?** Sí. Aprendí que en un híbrido la sugerencia solo ayuda si es buena: una cota mala no poda nada y hasta puede desordenar la búsqueda. También aprendí a reportar proporciones con intervalo, porque con 10 pedidos por nivel una diferencia de 4/10 a 2/10 no prueba ninguna tendencia.

### Piloto del estudio de hiperparámetros de PSO y del LLM como ajustador

**Tool:** Claude
**What I asked:** Ayuda para hacer el estudio de dos parámetros de PSO y la comparación del LLM como ajustador contra grid search y búsqueda aleatoria con el mismo número de configuraciones.
**What I got:** Sugerencias de como implementar código en los archivos: `tuning.py`, `hyper_pso.py`, `llm_tuner.py` y `plot_tuner.py`. La grilla de 5 × 5 sobre `n` y `c1 = c2` con 5 semillas mostró que `c` explica el 73 % de la variación y `n` solo el 4 %. Definimos "presupuesto igual" como 9 configuraciones por método, cada una con 5 corridas de 6.000 evaluaciones, y la mejor de cada método se volvió a medir con semillas nuevas.
**What I did with it:** Corrí `llm_tuner.py` con Ollama y `qwen2.5:3b`, generé la figura y completé la sección de la opción B con los resultados.
**Did I understand it?** Si, una llamada al LLM no es una evaluación de la función, así que comparamos por número de configuraciones y reportamos los tokens aparte. También entendí por qué hay que medir con semillas nuevas
