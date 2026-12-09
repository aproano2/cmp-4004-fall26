# Registro de uso de IA

Martín Cevallos y Karen Villavicencio · CMP 4004

El modelo evaluado fue Qwen2.5:3b en Ollama. Su configuración y sus resultados están en el informe. Este registro describe la asistencia recibida para desarrollar y documentar el proyecto.

## Parte 1 · Reglas de Nim

**Herramienta:** ChatGPT Codex.

**Solicitud:** Implementar las reglas en Python, comprobar jugadas legales e inválidas.

**Aporte:** Implementación de estados como tuplas, enumeración de movimientos, aplicación sin mutar el estado y detección de fin de partida.

**Uso:** Se incorporó `code/nim.py`. Se verificó que retirar tres fichas de la tercera pila transforma `(1, 2, 4)` en `(1, 2, 1)`, que las jugadas inválidas se rechazan y que el estado sin fichas no tiene movimientos.

**Comprensión:** Se comprende el juego Nim en su totalidad, y como va a trabajar el índice y cantidad respecto al estado de las pilas y fichas presentes.

## Parte 2 · Minimax y verificador

**Herramienta:** ChatGPT Codex.

**Solicitud:** Implementar Minimax con poda alfa-beta y un verificador independiente con programación dinámica. 

**Aporte:** Negamax con orden fijo y conteo de visitas, y cálculo independiente de posiciones ganadoras y decisiones óptimas.

**Uso:** Coincidieron el valor y la optimalidad en las 125 ternas de cero a cuatro fichas por pila. También se comprobó que cambiar el orden en la raíz conserva el valor y la optimalidad.

**Comprensión:** Se entiende la lógica detrás de Minimax y como fue implementado. Además, es importante reconocer que el verificar es totalmente independiente del enfoque que se utilice.

## Parte 3 · LLM puro e híbrido

**Herramienta:** ChatGPT Codex.

**Solicitud:** Implementar la consulta para elegir una jugada y para ordenar las jugadas de la raíz, con validación, medición de tiempo y caché.

**Aporte:** Cliente para Ollama, modo manual, almacenamiento de respuestas y verificación de la permutación del híbrido. Minimax vuelve al orden fijo si falla la consulta o la validación.

**Uso:** Se probaron formatos inválidos, jugadas ilegales, órdenes incompletos o duplicados y reutilización de la caché. En una comprobación real con `(1, 2, 4)`, el LLM puro eligió una jugada legal pero subóptima. El clásico y el híbrido visitaron 336 nodos cada uno.

**Comprensión:** El ejemplo permite distinguir legalidad de optimalidad y muestra por qué una permutación válida puede aportar poco. 

## Parte 4 · Informe y revisión de entrega

**Herramienta:** ChatGPT y ChatGPT Codex.

**Solicitud:** Revisar el informe, la presentación y el README, y comprobar la reproducción.

**Aporte:** Auditoría de las 900 ejecuciones, tabla de ocho ejes y cálculo reproducible de mediana, p95 y estabilidad. También se revisó la taxonomía de fallos y se comprobó la inclusión de la caché.

**Uso:** Se reviso que el Scorecard este completo, distinguir estabilidad de reproducción y cerrar la taxonomía. Se regeneraron las tablas y las figuras y se verificó la concordancia con los datos originales. No se modificaron las observaciones ni las respuestas del modelo.

**Comprensión:** La revisión distingue la estabilidad observada en tres semillas de la reproducción exacta de las decisiones con respuestas archivadas. Además, el scoreboard y la taxonomía ayudan a respaldar el análisis de los resultados.