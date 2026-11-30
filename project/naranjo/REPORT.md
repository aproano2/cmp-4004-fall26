# Planificación logística: enfoques clásico, con LLM e híbrido

Nicolás Naranjo · Andres Vega · Diego Changotasig

## Problema y motivación

## Enfoque clásico

## Enfoque con LLM

Se usa `qwen2.5:3b` mediante Ollama para producir directamente un plan en JSON. El prompt describe las ubicaciones, las rutas, los camiones, los paquetes, la capacidad, las precondiciones y la meta. El modelo devuelve una secuencia de acciones `load`, `drive` y `unload`; la comprobación de legalidad y de la meta corresponde al verificador independiente. La implementación registra la solicitud, la respuesta, la semilla, la configuración, los tiempos y los errores. El identificador de modelo suministrado se registra, pero no se comprueba automáticamente contra el servidor.

Durante el desarrollo se probaron cuatro versiones del prompt. En el primer ejemplo, la versión inicial movió un camión antes de cargar; la segunda produjo seis acciones válidas según revisión manual. En una instancia con dos paquetes y capacidad 1, la segunda versión omitió el segundo paquete y la tercera intentó cargarlo desde una ubicación distinta de la del camión. Una cuarta versión pidió un borrador de razonamiento, pero repitió el segundo fallo. Se conservó la tercera versión por ser más simple; sus solicitudes y respuestas se encuentran en `results/`. Estos casos son pruebas de desarrollo, no permiten estimar la tasa de éxito ni sustituyen la evaluación independiente.

## Arquitectura híbrida

## Diseño experimental

Para una evaluación provisional del método directo se generaron 100 instancias conectadas y resolubles, 25 por nivel, con la semilla 4004. Se ejecutó cada instancia con las semillas 1, 2 y 3, sin caché, con `qwen2.5:3b` (ID registrado `357c53fb659c`), temperatura 0.2, límite de 900 tokens y tiempo límite de socket de 120 segundos. Un simulador independiente verifica cada acción y la meta. El conjunto aún no ha sido acordado por el equipo y esta evaluación no compara los tres enfoques.

## Resultados

De las 300 ejecuciones, 8 produjeron planes válidos. Para las semillas 1, 2 y 3 se obtuvieron respectivamente 1/100, 4/100 y 3/100 planes válidos. En el nivel 1 fueron 1/25, 4/25 y 3/25. En los niveles 2, 3 y 4 fueron 0/25 para cada semilla. En cada uno de esos grupos de 0/25, el intervalo de Wilson del 95 % es aproximadamente [0 %, 13,3 %]. Las semillas repiten las mismas instancias, por lo que no se interpretan las 300 ejecuciones como 300 instancias independientes. Los resultados por semilla, intervalos y tiempos están en `results/direct-summary.json` y `results/direct-summary.csv`; la figura está en `results/direct-validity.svg`.

## Análisis de fallos

El verificador registra solo el primer fallo por ejecución. En 226 de las 292 ejecuciones inválidas, el primer fallo fue intentar cargar donde no estaba el camión. Cinco respuestas alcanzaron el límite de salida y se clasificaron como truncadas. Se conservan las respuestas originales y los registros evaluados en `results/direct-eval.jsonl` y `results/direct-evaluated.jsonl`.

## Aspectos en los que pudimos ser injustos

Estos resultados dependen del modelo, el prompt, la configuración y la distribución provisional de instancias. Los intervalos describen la incertidumbre por instancias dentro de cada semilla bajo sus supuestos; no representan una muestra acordada ni necesariamente representativa de otros problemas. El tiempo de generación depende del equipo y de la carga durante la ejecución.

## Recomendación para el despliegue

## Qué haríamos con tres meses más
