# AI Log - Capstone Project

## Parte 1

### Formato de los mapas, verificador y BFS

**Tool:** ChatGPT

**What I asked:** Ya tenía armada la estructura de los mapas en JSON, el verificador y el BFS, pero pedí ayuda para revisar si el formato servía para separar la validación del costo mínimo y ver qué podía simplificar en mi código.

**What I got:** Sugerencias para limpiar las validaciones de movimiento y confirmar que usar BFS como referencia de costo mínimo era la forma más directa de evaluar optimalidad.

**What I did with it:** Apliqué las mejoras sobre mi código y probé el verificador con una ruta válida, una diagonal, un muro y una ruta incompleta. También corrí mi BFS en el mapa de ejemplo (costo 8) y en un mapa bloqueado (`None`).

**Did I understand it?** Si, el verificador revisa las reglas del camino y BFS saca el mínimo real porque todos los pasos cuestan 1.

### A* con distancia Manhattan

**Tool:** ChatGPT

**What I asked:** Ya tenía la base de BFS y pedí ayuda para entender cómo adaptarlo a A* con `heapq` reutilizando mi lógica de vecinos y contando los nodos expandidos.

**What I got:** Explicaciones sobre cómo sumar el costo recorrido con la distancia Manhattan en la cola de prioridad y ejemplos de referencia para conectar ambos archivos.

**What I did with it:** Implementé A* sobre mi estructura. Al probarlo falló por un `ImportError` porque mi BFS tenía `obtener_vecinos` y la importación buscaba `vecinos`; corregí el nombre y comprobé que diera costo 8 (igual que BFS) expandiendo 8 nodos.

**Did I understand it?** Si, Manhattan estima los pasos mínimos con el camino despejado, así que nunca sobreestima el costo real cuando hay obstáculos.

### Generación de mapas y benchmark

**Tool:** ChatGPT

**What I asked:** Tenía la idea de generar mapas aleatorios con semillas fijas y guardar métricas en CSV, así que pedí ayuda para filtrar los mapas sin solución y definir qué columnas registrar.

**What I got:** Recomendaciones para validar cada mapa con mi BFS antes de guardarlo y sugerencias de columnas para tiempo, costo, validez y nodos expandidos.

**What I did with it:** Ajusté mi script para generar los 120 mapas (30 por tamaño con semillas 11, 22 y 33), corrí A* sobre todos y guardé los resultados en `results/classical.csv`, verificando que los 120 casos dieran el costo óptimo.

**Did I understand it?** Si, cada fila del CSV queda asociada a su mapa y permite comprobar si el costo coincide con el mínimo de BFS.

### Slides.md

**Tool:** ChatGPT

**What I asked:** Le pasé el borrador que ya teníamos armado de `slides.md` y le pedí que me ayudara a arreglarlo y mejorarlo, tanto en redacción como en la distribución de los 5 minutos entre las tres integrantes.

**What I got:** Una versión corregida y más ordenada de nuestro borrador en `slides.md`, junto con sugerencias para ajustar los tiempos de cada bloque y que la explicación fluyera mejor.

**What I did with it:** Revisé los ajustes sugeridos, dejé los que me servían en `slides.md` junto con nuestras cuatro gráficas del proyecto.

**Did I understand it?** Sí. Como el contenido base era nuestro, pude explicar sin problema mi parte de A* con el mapa de ejemplo y la gráfica de optimalidad, y los ajustes me ayudaron a controlar mejor el tiempo.

## Parte 2

### Entendimiento

**Tool:** Claude 

**What I asked:** Le pedí que me ayude a plantear la estructura de los archivos que tenia que hacer de codigo para luego poder hacer versiones de lo que yo creo que va en el codigo

**What I got:** Me ayudó a comprender cómo funcionaría el proyecto, los archivos que debería hacer cada uno para que pueda armar lo que yo creo que va en el código y luego recibir retroalimentacion, correcciones y mejoras al código

**What I did with it:** Con lo que me dijo hice los archivos, la cantidad de archivos sugeridos la tomé y empecé a crear código para luego pedir ayuda para verificar que hice bien y que podría ser corregido
**Did I understand it?** Si entendí, me quedó claro como funciona la parte del LLM para el proyecto y cómo es la estructura  de mi parte


### Verificación y corecciones a todos los archivos

**Tool:** Claude 

**What I asked:** Le pedí que revise el código que hice, que me muestre donde fallé y que me sugiera que corregir de cada archivo. También pedí bastante ayuda para bloques de código en la realización de los py que generaron figuras porque no recordaba bien cómo hacerlo
**What I got:** Recibi retroalimentación individual de cada archivo que le pasé, tomé sus correcciones e implemneté lineas de código y comenatrios
**What I did with it:** Usé las líneas de código en mis archivos, los comentarios también para que se entienda lo que hice. Luego implementé todo con Ollama y me guié de las instrucciones de cómo ejecutar los archivos
**Did I understand it?** Si entendí, ahora se bien como funciona [ython en la creación de figuras y pude aprender mejor como corregir algunas fallas que tenía, sobre todo en los porblemas que surgían en el código]

## Parte 3

### Diseñar el híbrido y la cota

**Tool**: Claude

**What I asked**: Le compartí el código de la parte 1 y le consulté cómo incorporar la ruta del LLM como cota dentro de A*, manteniendo la garantía de optimalidad.

**What I got**: Apoyo con la implementación de la condición de poda, la estructura del híbrido y algunas pruebas para verificar su funcionamiento.

**What I did with it**: Revisé el código y comprobé su funcionamiento en los 120 mapas. También probé diferentes escenarios con rutas óptimas, subóptimas e inválidas. Verifiqué que, al desactivar la cota, se expandiera exactamente la misma cantidad de nodos que en el A* original.

**Did I understand it?** Sí. Entendí que, si ya tengo una ruta válida de costo U, puedo descartar los nodos con g + h ≥ U, siempre que la heurística sea admisible, porque no mejorarían la solución disponible.


### Ablación, figuras y conclusión

**Tool**: Claude

**What I asked**: Le pedí apoyo con la generación de las figuras, el Duel Scorecard y la interpretación de algunos resultados experimentales.

**What I got**: Apoyo con el código de visualización y una sugerencia para comparar los resultados obtenidos con un escenario ideal en el que el LLM siempre proporcionara una ruta óptima.

**What I did with it**: Revisé las cifras utilizando los archivos hybrid.csv, ablation.csv y llm.csv. Analicé los resultados y redacté las secciones correspondientes a mi parte del reporte. Comprobé que el híbrido encontró 360 de 360 rutas óptimas y que el uso de la cota permitió ahorrar 44 expansiones de nodos en total.

**Did I understand it?** Sí. Lo que más me llamó la atención fue que, incluso en un escenario ideal, el ahorro de nodos no compensaría el tiempo de consulta al LLM. Entendí que incorporar un modelo de lenguaje no necesariamente mejora la eficiencia de un algoritmo y que es importante evaluar tanto sus beneficios como su costo computacional.
