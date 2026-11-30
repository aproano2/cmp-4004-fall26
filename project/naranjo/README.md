# Planificación logística

Proyecto final de CMP 4004: comparación entre búsqueda en anchura, planificación directa con un LLM y traducción de lenguaje natural a PDDL mediante un LLM seguida de búsqueda. El proyecto está en desarrollo. Por ahora solo hay una instancia de ejemplo para desarrollo, no un resultado del experimento.

## Formato compartido de las instancias

Cada instancia es un objeto JSON con un identificador único `id`, una lista de ubicaciones `locations`, una lista de rutas bidireccionales `roads` (pares de ubicaciones), un objeto `trucks` que relaciona cada camión con su ubicación inicial, una capacidad entera `capacity` por camión y un objeto `packages` que relaciona cada paquete con sus ubicaciones de origen `origin` y destino `destination`. Consulte `data/example.json`.

Los paquetes empiezan en sus lugares de origen, fuera de los camiones. Un plan es válido si todos los paquetes terminan fuera de un camión y en su destino. Un camión puede circular por una ruta en cualquier dirección, cargar un paquete que esté en su ubicación si tiene capacidad, o descargar un paquete que transporte en su ubicación. Cada acción cuesta un paso.

Cada plan es un objeto JSON con una lista `actions`. Las acciones tienen las siguientes formas:

```json
[
  {"action": "load", "truck": "t1", "package": "p1", "location": "a"},
  {"action": "drive", "truck": "t1", "from": "a", "to": "b"},
  {"action": "unload", "truck": "t1", "package": "p1", "location": "b"}
]
```

## Enfoque directo con LLM

Inicie Ollama por separado y tenga disponible `qwen2.5:3b`. Ejecute desde este directorio:

```sh
python -m unittest discover -s code -p 'test_direct.py' -v
python code/direct.py data/example.json --output results/my-example.jsonl --seeds 1
```

Elija un nombre de archivo de salida nuevo para cada ejecución. Use `--resume` con los argumentos originales para continuar una ejecución interrumpida. Use `--bypass-cache` para generar respuestas nuevas, por ejemplo, para la prueba de reproducibilidad de cinco llamadas. La caché guarda las respuestas originales y el tiempo de generación. Para ver todas las opciones, ejecute `python code/direct.py --help`.

Los planes generados aún no se validan de forma independiente. El estado `ok` solo indica que la respuesta contiene una lista `actions`. El tiempo límite corresponde al socket HTTP y no garantiza un límite de tiempo total.

### Pruebas de prompts durante el desarrollo

Se probaron dos prompts con `data/example.json`, semilla 1, temperatura 0 y un límite de salida de 700 tokens. La primera respuesta desplazó un camión antes de cargar su paquete, por lo que fue inválida. El segundo prompt añadió una indicación para seguir el estado de cada camión y su carga, y cargar antes de circular. Su respuesta de seis acciones es válida según una revisión manual de este ejemplo. El segundo prompt también pide descargar solo en los destinos, aunque el dominio permite descargas intermedias. Las solicitudes y respuestas se guardaron en `results/direct-example.jsonl` y `results/direct-example-v2.jsonl`. Estas son observaciones de desarrollo, no resultados del experimento.

En `data/dev-two-packages.json`, un camión de capacidad 1 debe entregar dos paquetes. Con la segunda versión del prompt, el plan entregó solo el primero. Una tercera versión pidió comprobar todos los paquetes y volver por los que quedaran atrás. En la respuesta, el camión intentó cargar el segundo paquete en `a` mientras estaba en `b`, por lo que el plan también es inválido. Las respuestas y solicitudes están en `results/direct-dev-two-packages.jsonl` y `results/direct-dev-two-packages-v2.jsonl`. Ambas pruebas usaron la semilla 1, temperatura 0 y un límite de 700 tokens. La versión actual del prompt es la tercera.
