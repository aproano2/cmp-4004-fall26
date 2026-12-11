# AI_LOG · HW3 Optimization

**Equipo:** Daniel Salazar, Andretty Ochoa y Jalil Chano.  
**Política de referencia:** [`resources/ai-policy.md`](../../../resources/ai-policy.md).

## Alcance del apoyo de IA

Claude Code y Codex se utilizaron como herramientas de apoyo para implementar, adaptar, depurar, probar y documentar el proyecto. El apoyo incluyó generación de código y borradores de texto, además de explicaciones técnicas. Por ello, este registro identifica qué produjo cada herramienta, qué decisiones quedaron incorporadas y qué evidencia respalda la validación.

Se distinguen dos usos: la asistencia de programación para desarrollar la entrega y el modelo de Ollama que forma parte del experimento. Los resultados del modelo experimental se evalúan y contabilizan por separado; no se presentan como trabajo manual del equipo ni como validación del código de integración.

## Daniel Salazar

### Herramienta y apoyo solicitado

Utilicé Claude Code como herramienta de apoyo para la programación, la depuración, la integración y la documentación del proyecto. El apoyo comprendió:

- Organización del trabajo y definición del contrato común en `equipo/INDICACIONES.md`.
- Base experimental: `budget.py`, `problemas.py`, `correr_todo.py` y `tests/test_contrato.py`.
- Baselines en `baselines.py`.
- Brazo LLM: `llm_ollama.py`, `evaluador_heuristicas.py` y `brazo_llm.py`.
- Experimento de Rastrigin rotada, `resumen.py` e integración de las partes de Andretty y Jalil.
- Apoyo en la redacción de `REPORT.md` y la preparación del notebook.

### Decisiones del proyecto

Se eligió TSP como problema combinatorio y la opción A para el brazo LLM: generación de código de heurísticas. Para la comparación de optimizadores se fijaron presupuestos de 10 000 × dimensión en continuo y 1 000 × número de ciudades en TSP. Los hiperparámetros por defecto se fijaron antes de la corrida principal; el estudio de ajuste del GA se mantuvo separado.

### Correcciones y tratamiento de fallos

1. **Heurísticas no deterministas.** En una corrida inicial, algunas propuestas utilizaban `np.random.random()` y obtenían ventajas por variación aleatoria. Se detuvo esa corrida y se modificó el evaluador para construir cada tour dos veces con distinto azar global. Las propuestas que no superan esa comprobación se registran como `no_determinista`. Después se repitió el experimento. Esta comprobación detecta discrepancias observadas entre ejecuciones; no constituye una demostración general de determinismo.
2. **Reutilización de caché.** Las respuestas almacenadas se reutilizaron cuando coincidían el prompt y la semilla, conservando el registro de las llamadas.
3. **Legibilidad de resultados.** En la integración, los paneles continuos de escalado y de cajas pasaron a escala logarítmica para distinguir métodos cuyos valores quedaban superpuestos en escala lineal.
4. **Error del servicio LLM.** Ollama devolvió un error 500 en una petición de la semilla 7. Se incorporaron hasta cuatro reintentos de la misma petición. Al persistir el fallo, se registró como `error_llm` y se contabilizó dentro del presupuesto, en vez de detener la corrida o eliminar ese intento del registro.

### Validación registrada en la integración

En la integración final ejecutamos y verificamos **258 pruebas aprobadas**. El runner comprueba el consumo exacto del presupuesto, la validez de la solución devuelta y su coincidencia con el mejor valor de `Budget`. El estudio de hiperparámetros se repitió con la base final y el CSV resultante coincidió byte a byte con el anterior. Estas verificaciones de integración se distinguen de las 149 pruebas ejecutadas durante la preparación local de las partes de Andretty y Jalil.

**Qué revisé y qué puedo explicar sin ayuda:** «Revisé el contrato común, el runner, las baselines y el evaluador del brazo LLM; puedo explicar cómo contamos las evaluaciones, verificamos la reproducibilidad y registramos los fallos, los tokens y el tiempo del modelo».

## Andretty Ochoa

### Herramienta y apoyo solicitado

Codex, como herramienta de apoyo para programación, depuración, pruebas y documentación, siguiendo la consigna, `equipo/INDICACIONES.md` y el issue #12. Se incorporó código generado con asistencia de IA para `alg_ga.py`, `alg_sa.py` y `estudio_hiper.py`, junto con pruebas, procesamiento de CSV, tabla, heatmaps y análisis descriptivo.

GA y SA se implementaron sin reutilizar una implementación previa de esos algoritmos del studio. La expresión **“desde cero”** describe esa procedencia del código; no significa que se desarrollaran sin asistencia de IA.

### Decisiones técnicas incorporadas

- **GA continuo:** selección por torneo, cruce BLX-α, mutación gaussiana, recorte al dominio y elitismo de una solución. La probabilidad de mutación se aplica por gen.
- **GA para TSP:** cruce OX para conservar una permutación válida y mutación por inversión de un segmento. La probabilidad de mutación se aplica por individuo.
- **SA:** vecinos gaussianos en continuo y movimientos 2-opt en TSP. La temperatura inicial se calibra con evaluaciones que cuentan dentro del presupuesto; el enfriamiento exponencial depende de las evaluaciones disponibles.
- **Protocolo común:** toda candidata puntuada pasa por `budget(x)` y el azar del algoritmo procede del `rng` recibido.

### Depuración y validación

Se corrigió la conservación de la mejor candidata cuando el presupuesto termina a mitad de una generación. También se evitó volver a contar la evaluación de la solución élite y se comprobó que la solución devuelta corresponde al mejor valor registrado.

Las pruebas verifican presupuesto exacto, límites del dominio, permutaciones completas, reproducibilidad con la misma semilla y recuperación de una mejora obtenida en la última evaluación. Estas comprobaciones forman parte de las **149 pruebas aprobadas de la entrega local conjunta**.

### Estudio de hiperparámetros y evidencia

Se ejecutaron **160 corridas reales**: cuatro poblaciones {20, 50, 100, 200} × cuatro probabilidades de mutación {0.01, 0.05, 0.1, 0.2} × cinco semillas × dos problemas, Rastrigin 10 y TSP 30. Cada corrida usó, respectivamente, 100 000 o 30 000 evaluaciones: **10 400 000 evaluaciones en total**.

Los datos se conservaron en `results/hiper_ga.csv`; la tabla y los dos heatmaps se generaron a partir de ese archivo. El análisis compara la variación entre medianas de configuraciones con la dispersión entre semillas, sin presentar esa comparación descriptiva como una prueba de significancia. Los resultados del estudio no se utilizaron para cambiar los defaults de la comparación principal.

La ejecución inicial utilizó un soporte local provisional identificado en los metadatos. Después se repitió el estudio con la base final y se confirmó la coincidencia de los CSV, como se describe en la sección de validación de la integración.

**Qué revisé y qué puedo explicar sin ayuda:** «Revisé las implementaciones de GA y SA y el estudio de hiperparámetros; puedo explicar los cruces BLX-α y OX, el elitismo, la mutación, la calibración de temperatura y cómo interpretamos las medianas y la dispersión entre semillas».

## Jalil Chano

### Herramienta y apoyo solicitado

Codex, como herramienta de apoyo para adaptar código del curso, depurar casos límite, preparar pruebas y construir las visualizaciones, siguiendo `equipo/INDICACIONES.md` y el issue #13.

Los aportes incluyen `alg_pso.py`, `alg_abc.py` y `alg_aco.py`, adaptados de `studios/week-11/swarm.py`; `figuras.py`; pruebas de enjambre y de lectura de CSV; y datos sintéticos identificados para verificar el dibujo. Los algoritmos de enjambre se reconocen como adaptaciones del studio, con cambios descritos en sus docstrings.

### Decisiones técnicas y correcciones

- Se adoptó la firma `(budget, problema, rng, **params)`, con defaults explícitos y azar proporcionado por el runner.
- PSO y ABC se restringieron a continuo; ACO utiliza `problema.dist` para TSP. Los tipos no aplicables se rechazan con `NotImplementedError`.
- PSO mantiene `clamp=True`. En ACO, cada tour puntuado consume una evaluación.
- Se actualiza la mejor solución después de cada evaluación, incluidas poblaciones o colonias incompletas y mejoras obtenidas por scouts de ABC.
- Se evitó que una fuente de ABC se seleccionara a sí misma como vecina.
- ACO calcula pesos de selección en el dominio logarítmico para mejorar la estabilidad numérica y contempla distancias cero entre ciudades coincidentes.

### Validación automática y visualizaciones

Las pruebas cubren presupuesto exacto, reproducibilidad, límites del dominio, permutaciones válidas, presupuestos pequeños, tipos no aplicables, distancias cero y mejoras en la última evaluación. Forman parte de las **149 pruebas locales conjuntas**; no se suman a las 258 pruebas de integración como si fueran verificaciones independientes.

Las figuras leen CSV con `csv`, procesan datos con NumPy y se dibujan con Matplotlib, sin pandas. Se prepararon nueve curvas de convergencia con mediana e IQR de diez semillas y evaluaciones en el eje horizontal, además de escalado, cajas de valores finales y costo LLM por ronda. Los colores se mantienen por algoritmo y las baselines se distinguen con líneas punteadas. Los problemas continuos se representan en escala logarítmica donde corresponde.

Durante el desarrollo, los CSV sintéticos se guardaron en `code/tests/datos_prueba/`, separados de `results/`, y sus figuras se marcaron visiblemente. Se utilizaron para comprobar lectura, etiquetas y bandas, no para afirmar rendimiento de algoritmos ni costos reales del LLM. La revisión visual asistida comprobó la legibilidad de los gráficos de prueba y de los heatmaps del estudio real.

**Qué revisé y qué puedo explicar sin ayuda:** «Revisé las adaptaciones de PSO, ABC y ACO y la generación de figuras; puedo explicar el control de velocidad de PSO, las fases de ABC, las feromonas de ACO y cómo representamos la convergencia con mediana e IQR usando evaluaciones como eje horizontal».

## Brazo LLM del experimento

- **Modelo y configuración:** `qwen2.5:3b` en Ollama local, temperatura 0.7 y semilla por llamada calculada como `semilla × 1000 + llamada`.
- **Unidad de comparación:** heurísticas candidatas evaluadas sobre las mismas instancias. Este presupuesto se distingue del número de evaluaciones de soluciones usado por GA, SA y los algoritmos de enjambre. Los tokens y el tiempo se reportan aparte.
- **Resultado del experimento:** 390 candidatos contabilizados en diez semillas, con 324 válidos (83,1 %) y 66 fallos (16,9 %). Los fallos se conservan y clasifican en seis tipos: salida inválida, error de ejecución, sintaxis, no determinista, rechazado y `error_llm`; no se descartan para mejorar artificialmente la tasa de éxito.
- **Interpretación de la tasa:** “válido” se refiere al estado del evaluador; no equivale por sí solo a una tasa de compilación ni demuestra la calidad de la heurística. La clasificación de fallos permite distinguir esos aspectos.
- **Trazabilidad:** `.llm_cache/` conserva prompt, opciones, respuesta, tokens y tiempo de las llamadas registradas. `results/llm_candidatos.jsonl` conserva los candidatos y su estado; los errores de servicio se registran aunque no produzcan un programa utilizable.

## Evidencia y revisión individual

Realizamos las corridas y las verificaciones de integración en el entorno local del proyecto. Los CSV, la caché y los registros de ejecución respaldan los resultados; las pruebas automáticas y la revisión visual complementan nuestra revisión del trabajo.

Las declaraciones de revisión individual se incluyen en la sección de cada integrante. Codex también se utilizó como apoyo para organizar y mejorar la redacción de este registro.
