# Análisis del método directo

Desde `naranjo/`, después de evaluar los planes con el verificador:

```sh
python3 code/analyze_direct.py data/direct-eval.json results/direct-evaluated.jsonl results/direct-summary
```

Cambie la ruta del archivo evaluado por la que produzca el verificador. El comando crea `results/direct-summary.json` y `results/direct-summary.csv`. No sobrescribe archivos existentes. Para las pruebas, ejecute `python3 -m unittest discover -s code -p 'test_analyze_direct.py' -v`.

El archivo evaluado debe ser JSONL, con una fila por instancia y semilla. Cada fila requiere `instance_id`, `seed`, `level`, `valid` (booleano) y `failure_category` (texto para un fallo o null para un éxito). Los campos `cached` y `generation_seconds` permiten resumir tiempos. El conjunto de datos debe ser un arreglo JSON con `id` y `level`. El programa comprueba identificadores, niveles, duplicados y que todas las instancias tengan todas las semillas presentes. Una semilla ausente por completo no se puede detectar a partir de los resultados: confirme que estén las semillas previstas.

Cada fila de salida corresponde a un nivel y una semilla, o a todas las instancias de esa semilla. El denominador de `fraction_valid` es el número de instancias de esa fila, incluidos fallos de generación. Las categorías cuentan fallos por instancia y semilla. El intervalo de Wilson del 95 % usa las instancias como unidades y no combina las semillas como si fueran instancias independientes. Es un intervalo binomial descriptivo, cuya interpretación como intervalo de población requiere que las instancias sean muestras independientes y representativas. No mide la variación entre semillas ni convierte un conjunto fijo en una muestra aleatoria.

Las estadísticas de tiempo usan solamente `generation_seconds` disponibles de llamadas sin caché. `fresh_generation_time_n` indica su denominador. Los tiempos nulos, incluidos tiempos de espera sin medición de generación, no entran en la media ni en la mediana. Los datos y parámetros exactos del experimento deben acompañar los resultados.
