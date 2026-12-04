# Registro de uso de IA — Duelo 3 (Optimización)

**Herramienta:** Claude (Opus 4.6)


## 1. Algoritmos (`code/problems.py`, `code/continuous.py`, `code/tsp_algs.py`)

**Qué pedimos:** Al menos tres algoritmos, uno desde cero, y las dos líneas base.
**Qué obtuvimos:** La IA escribió el GA (codificación real con BLX-α; OX + inversión para TSP), el SA (paso adaptativo en continuo, 2-opt en TSP), el ABC discreto para TSP y el hill climbing con reinicios. Ninguno parte del código del studio; los llamamos "desde cero" en ese sentido, y aquí declaramos que los escribió la IA. PSO, ABC continuo y ACO se adaptaron del studio: cotas genéricas, presupuesto parcial y ruleta vectorizada en el ACO. En el ABC, `limit` pasó de 40 a n_fuentes·d (regla de Karaboga).
**Qué hicimos con eso:** Corrimos los 38 tests. El SA continuo salió débil en la primera prueba. La IA encontró que la calibración de T0 usaba movimientos de todas las coordenadas mientras el algoritmo mueve una sola (un bug real) y lo corrigió. Después hizo un piloto de 3 semillas para la temperatura final (10⁻⁴, 10⁻⁶, 10⁻⁸). Ese piloto está declarado en el REPORT §7 y sus semillas (0–2) no se reusan.
**¿Lo entendimos?** OX siempre da una permutación válida porque copia un tramo de un padre y completa con el orden del otro. El SA acepta un empeoramiento Δ con probabilidad exp(−Δ/T), y T baja geométricamente a lo largo de todo el presupuesto. El ABC tiene tres fases: las empleadas mejoran su fuente, las observadoras eligen fuentes según su calidad y las exploradoras abandonan una fuente tras `limit` fallos.

## 2. Bake-off y análisis (`code/run_experiments.py`, `code/analyze.py`)

**Qué pedimos:** La comparación con 10 o más semillas, las gráficas de convergencia con eje en evaluaciones y las pruebas contra random search.
**Qué obtuvimos:** 1 080 corridas en paralelo, trazas en ~60 puntos log-espaciados del eje de evaluaciones, mediana e IQR, Mann–Whitney implementado a mano y 5 figuras. Al revisar los números, la IA encontró un error suyo: el umbral de éxito de Rastrigin (f < 1) contaba como éxito el mínimo local de 0,995. Lo corrigió a 0,5 y lo declaró en el REPORT §7 como corrección hecha después de ver los datos.
**Qué hicimos con eso:** Revisamos las figuras y la tabla contra los CSV crudos. Decidimos reportar arriba, y no esconder, que el SA pierde contra random search en Rastrigin-2 y que NN+2opt le gana al ACO en TSP-30.
**¿Lo entendimos?** Usamos mediana e IQR porque hay semillas que divergen. Por ejemplo, el PSO en Rosenbrock-30 tiene media 5 629 pero mediana 21,6, así que la media no representa una corrida típica.

## 3. Hiperparámetros, GA ajustado y control de estructura

**Qué pedimos:** La grilla de al menos dos parámetros con 5 semillas, tabla y heatmap.
**Qué obtuvimos:** La grilla población × σ del GA en dos problemas, una descomposición de varianza para decir qué importó y dos experimentos extra que propuso la IA. El primero, "GA-tuned", corre la mejor celda con las semillas del bake-off, guardado aparte para no mezclar un algoritmo ajustado con otros sin ajustar. El segundo es un control con Rastrigin desplazado y rotado, para probar si el ABC ganaba por las abejas o por la separabilidad.
**Qué hicimos con eso:** Aceptamos ambos. El control cambió nuestra conclusión, la ventaja del ABC desaparece al rotar.
**¿Lo entendimos?** Una función separable se puede optimizar coordenada por coordenada. El movimiento del ABC cambia una sola coordenada, así que en Rastrigin resuelve d problemas de 1 dimensión. Al rotar, las coordenadas se mezclan y esa ventaja se pierde.

## 4. Brazo LLM (`code/funsearch.py`, `code/run_llm_arm.py`, `code/llm.py`)

**Qué pedimos:** La opción A (FunSearch) contra un GA sobre parámetros, con presupuesto igual.
**Qué obtuvimos:** Un esqueleto constructivo que siempre devuelve un tour válido; un sandbox que filtra el AST, recorta los builtins y corre cada programa en un proceso aparte con timeout; una clasificación de fallas (no_code, syntax_error, rejected, runtime_error, invalid_output, timeout); y la definición de presupuesto (1 unidad = 1 llamada al evaluador, cobrada aunque el código falle). `llm.py` es el mismo cliente con caché del HW2, con topes más bajos. Los tests usan un backend `fake` con respuestas rotas a propósito para comprobar que cada falla se cuenta.
**Qué hicimos con eso:** Lo corrimos en nuestra laptop con Ollama (`python code/run_llm_arm.py all`, 526 s). La IA leyó los CSV y la mejor heurística y escribió la §6. Además encontró que el docstring del programa del LLM no describe lo que hace su código, y propuso un chequeo fuera de presupuesto: la misma idea con constante 0,5 en vez de 1. Lo declaramos en el reporte como análisis a posteriori.
**¿Lo entendimos?** La heurística ganadora, −d(i,j) + máx_u [d(i,u) + d(j,u)], prefiere visitar antes las ciudades periféricas, igual que el peso negativo que encontró el GA. Además, el LLM puede escribir cualquier cosa, pero el esqueleto solo le deja elegir entre ciudades no visitadas. Por eso el tour siempre es válido y el evaluador sigue siendo sólido. Es el patrón LLM-Modulo de la semana 9.


