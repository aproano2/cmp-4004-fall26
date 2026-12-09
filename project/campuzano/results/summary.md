# Resumen generado por code/analyze.py

Instancias: 100. Corridas: 1300. Intervalos: bootstrap 95 % sobre instancias.

## Global
| Brazo | Éxito | Óptimo | Latencia s (mediana / p95) | Tokens por instancia | Llamadas | Respuestas distintas entre semillas |
|---|---|---|---|---|---|---|
| Clásico (BFS) | 100.0 % [100.0, 100.0] | 100.0 % [100.0, 100.0] | 0.02777 / 0.2923 | 0.0 [0.0, 0.0] | 0.0 | 1.00 |
| LLM solo | 3.0 % [1.0, 5.7] | 2.7 % [0.7, 5.3] | 5.783 / 42.57 | 97.1 [93.5, 101.2] | 1.0 | 2.58 |
| Híbrido | 34.0 % [25.3, 43.0] | 19.3 % [12.3, 27.0] | 17.69 / 44.41 | 882.9 [794.6, 969.3] | 8.9 | 1.92 |
| Sin LLM: azar | 14.7 % [9.7, 20.0] | 9.3 % [5.3, 14.0] | 0.002016 / 0.002807 | 0.0 [0.0, 0.0] | 0.0 | 2.86 |
| Sin LLM: Hamming | 81.0 % [74.3, 87.3] | 64.0 % [55.3, 72.3] | 0.0007547 / 0.003098 | 0.0 [0.0, 0.0] | 0.0 | 1.97 |

## Éxito por nivel
| Brazo | d=2 | d=3 | d=4 | d=6 |
|---|---|---|---|---|
| Clásico (BFS) | 100.0 % [100.0, 100.0] | 100.0 % [100.0, 100.0] | 100.0 % [100.0, 100.0] | 100.0 % [100.0, 100.0] |
| LLM solo | 8.0 % [1.3, 14.7] | 4.0 % [0.0, 10.7] | 0.0 % [0.0, 0.0] | 0.0 % [0.0, 0.0] |
| Híbrido | 82.7 % [68.0, 94.7] | 38.7 % [21.3, 56.0] | 14.7 % [4.0, 28.0] | 0.0 % [0.0, 0.0] |
| Sin LLM: azar | 36.0 % [24.0, 49.3] | 18.7 % [8.0, 30.7] | 4.0 % [0.0, 8.0] | 0.0 % [0.0, 0.0] |
| Sin LLM: Hamming | 100.0 % [100.0, 100.0] | 100.0 % [100.0, 100.0] | 92.0 % [84.0, 98.7] | 32.0 % [21.3, 44.0] |

## Camino óptimo por nivel
| Brazo | d=2 | d=3 | d=4 | d=6 |
|---|---|---|---|---|
| Clásico (BFS) | 100.0 % [100.0, 100.0] | 100.0 % [100.0, 100.0] | 100.0 % [100.0, 100.0] | 100.0 % [100.0, 100.0] |
| LLM solo | 6.7 % [1.3, 13.3] | 4.0 % [0.0, 10.7] | 0.0 % [0.0, 0.0] | 0.0 % [0.0, 0.0] |
| Híbrido | 54.7 % [36.0, 72.0] | 20.0 % [6.7, 36.0] | 2.7 % [0.0, 8.0] | 0.0 % [0.0, 0.0] |
| Sin LLM: azar | 22.7 % [12.0, 36.0] | 13.3 % [4.0, 24.0] | 1.3 % [0.0, 4.0] | 0.0 % [0.0, 0.0] |
| Sin LLM: Hamming | 100.0 % [100.0, 100.0] | 85.3 % [72.0, 96.0] | 65.3 % [50.7, 78.7] | 5.3 % [1.3, 10.7] |

## Ablación (diferencia pareada de éxito, puntos porcentuales)
| Comparación | Diferencia |
|---|---|
| Híbrido vs. Sin LLM: azar | 19.3 pp [12.0, 27.0] |
| Híbrido vs. Sin LLM: Hamming | -47.0 pp [-55.3, -39.0] |
| Híbrido vs. LLM solo | 31.0 pp [22.3, 39.7] |

## Taxonomía de fallos (número de corridas)
| Brazo | callejon_sin_salida | formato | inicio_incorrecto | no_llega | ok | palabra_inexistente | salto_ilegal | sin_presupuesto |
|---|---|---|---|---|---|---|---|---|
| Clásico (BFS) | 0 | 0 | 0 | 0 | 100 | 0 | 0 | 0 |
| LLM solo | 0 | 4 | 11 | 2 | 9 | 67 | 207 | 0 |
| Híbrido | 1 | 0 | 0 | 0 | 102 | 0 | 0 | 197 |
| Sin LLM: azar | 30 | 0 | 0 | 0 | 44 | 0 | 0 | 226 |
| Sin LLM: Hamming | 8 | 0 | 0 | 0 | 243 | 0 | 0 | 49 |

Híbrido: elecciones fuera de la lista rechazadas = 1419 de 2667 llamadas.

## Ejemplos de fallos
- Sin LLM: Hamming · `callejon_sin_salida` · d4-074 (semilla 1): `herb hero zero`
- Sin LLM: Hamming · `sin_presupuesto` · d4-057 (semilla 3): `mote vote note none pone pore fore fort ford fora fork folk foll`
- Sin LLM: azar · `callejon_sin_salida` · d2-006 (semilla 1): `ache acre acme acne`
- Sin LLM: azar · `sin_presupuesto` · d2-001 (semilla 2): `tyke dyke dike dice mice mike mine mini mint dint pint pent lent`
- Híbrido · `callejon_sin_salida` · d6-099 (semilla 1): `tole told hold hole holy hols hots`
- Híbrido · `sin_presupuesto` · d2-011 (semilla 1): `code mode mole mold hold sold solo`
- LLM solo · `formato` · d3-034 (semilla 3): `nose`
- LLM solo · `inicio_incorrecto` · d2-008 (semilla 3): `hogs hogs hogs holy holy`
- LLM solo · `no_llega` · d2-002 (semilla 2): `prig prim`
- LLM solo · `palabra_inexistente` · d2-004 (semilla 3): `burp burr furp fury`
- LLM solo · `salto_ilegal` · d2-001 (semilla 1): `tyke peek peal peal pore torr tore`

## Reproducibilidad
LLM, misma semilla, 5 repeticiones sin caché, 8 instancias: 1.88 respuestas distintas de media (máximo 2).
