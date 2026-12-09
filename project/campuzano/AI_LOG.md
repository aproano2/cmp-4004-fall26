# AI_LOG

## Capstone: elección del problema

**Tool:** Claude Code (Claude Sonnet 5.5)
**What I asked:** Analizar el repositorio del curso y decir qué proyecto era el más fácil de hacer.
**What I got:** Recomendación de word ladders (BFS, LLM, híbrido con verificador).
**What I did with it:** Acepté la recomendación y pedí que armara el proyecto.
**Did I understand it?** Sí. Word ladders cumple los cuatro requisitos del enunciado:
- **Corrección verificable sin LLM:** revisar una respuesta es mecánico. El código comprueba que cada palabra esté en el diccionario y que cambie exactamente una letra respecto a la anterior.
- **Dificultad ajustable:** basta con cambiar la distancia mínima entre la palabra inicial y la meta (usamos 2, 3, 4 y 6 pasos); también se podría cambiar el largo de las palabras.
- **100 o más instancias:** con un diccionario de unas 2 000 palabras se generan cientos de pares con solución garantizada, porque BFS confirma que el camino existe.
- **Corre en una laptop:** el grafo y BFS ocupan poca memoria y tardan milisegundos. Lo lento es el LLM: el benchmark completo tomó unas 2,5 horas en CPU, pero sin GPU ni API de pago.

## Capstone: implementación y documentación

**Tool:** Claude Code (Claude Sonnet 5.5; Claude Opus 5.5 para el reporte y las diapositivas)
**What I asked:** Implementar el proyecto de word ladders que elegí, con los tres brazos, el benchmark y la documentación.
**What I got:** El código (BFS, verificador, brazos, generador de instancias, benchmark, análisis y pruebas) y los borradores de README, reporte y diapositivas, generados con Claude Code a partir del problema que elegí.
**What I did with it:** Aprobé el diseño y ejecuté el benchmark en mi laptop (unas 2,5 horas), siguiendo el avance cada 5 minutos. Revisé el código generado y los resultados del reporte, y verifiqué que las métricas y figuras coincidieran con las ejecuciones del benchmark. Analicé por qué el LLM era lento en mi hardware y cuánto cambiaría con una GPU. La conclusión principal: el LLM ayuda frente al azar, pero una heurística simple le gana. Confirmé el formato de entrega y lo subí por pull request.
**Did I understand it?**
- ¿Por qué BFS encuentra la ruta más corta? Explora las palabras por capas: evalúa primero todas las opciones a un paso de distancia, luego las que están a dos, y así sucesivamente. Dado que cada movimiento tiene el mismo costo, la primera vez que alcanza el objetivo garantiza haberlo hecho en la menor cantidad de pasos posible.
- ¿Qué asegura el enfoque híbrido? Que si el sistema reporta éxito, la solución es necesariamente válida, ya que el código restringe las elecciones únicamente a palabras permitidas. Sin embargo, no garantiza que siempre logre encontrar una ruta ni que esta sea la más corta.
- ¿Qué revela el estudio de ablación? Aunque el LLM orienta la búsqueda mejor que el azar (con una ventaja de 19 puntos), una heurística sencilla basada en contar cuántas letras difieren respecto a la palabra objetivo lo supera por 47 puntos.
