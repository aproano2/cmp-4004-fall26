# Experimento adicional · LLM y combos de cafetería

El experimento principal del HW3 usa la opción B para ajustar PSO.

También le pedimos al LLM resolver directamente un problema de combos de cafetería: maximizar puntaje con presupuesto, 1 plato y 1 bebida obligatorios, a lo sumo un acompañante y un postre, máximo un producto con cafeína, filtros vegetariano o sin lácteos, y $1 de descuento con los cuatro productos. Fueron 30 pedidos de 12 a 64 productos (`code/cafeteria.py`). Un *backtracking* con ramificación y poda encontró el óptimo en los 30 pedidos. En las corridas del prompt v1, el tiempo del método clásico tuvo una mediana de 0.24 ms y un máximo de 2.67 ms. El LLM lo encontró en 1/30 [IC Wilson 0.01, 0.17] y dio combos válidos en 8/30, tardando 8–20 s por pedido (37.817 tokens de entrada y 1.021 de salida). Los 30 combos tuvieron exactamente dos productos, igual que el ejemplo del prompt, y el precio que reportó fue incorrecto en 30/30. Sin ese ejemplo (prompt v2) dejó de copiar los dos productos, pero rompió más el presupuesto (18/30 contra 6/30).

![Resultados de la opción C](fig/cafeteria_resultados.png)
