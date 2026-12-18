---
title: "Etapa 9 · Prueba 2024–2025, una sola vez"
subtitle: "TFI · Producción de petróleo del primer año (Q12) de pozos horizontales nuevos de Vaca Muerta"
---

**Universidad Nacional de Cuyo · Facultad de Ingeniería · Diplomatura de Posgrado en Inteligencia Artificial**

**Estudiante:** Lucila Moreno · **Tutor:** Reynier Leyva La O · **Fecha:** 20/11/2026

> **Declaración de uso de IA generativa (consigna §8).** Este documento, los scripts `src/09_prueba.py` y `src/figuras_entregables/e09_prueba.py`, el notebook `notebooks/09_prueba_colab.ipynb`, los gráficos y los archivos de `resultados/prueba/`, `resultados/prueba_ensayo/` y `resultados/verificacion/09_ensayo_entorno_claude/` fueron generados con IA generativa (Claude, Anthropic). La estudiante ejecutó en Google Colab, sin modificar el código, el ensayo y la apertura única de la prueba, y confirmó la apertura después de revisar el ensayo. Claude recalculó después, con código independiente, los MAE, el bootstrap del modelo secundario y la predicción de un pozo a partir de `predicciones.csv`. Se trabajó con `datos/procesados/tabla_pozos.csv` y `config/08_modelo_final.json`, con sus huellas SHA-256 verificadas antes de leer. La estudiante es responsable de su pertinencia.

**Marcas:** [V] verificado con los datos; [S] supuesto o criterio propio; [D] decisión de la estudiante.

## 1. Objetivo y resultado en una línea

Medir el error en pozos que ningún modelo vio: los 619 pozos con primera producción en 2024 y 2025. Se usan los modelos, las formas del objetivo y los hiperparámetros fijados en la etapa 8, reentrenados con 2016–2023. Es el paso que responde **P1**.

**Resultado:** en 2024–2025, **todos los modelos de aprendizaje automático, salvo Ridge (a), tienen un error significativamente menor que la referencia por área (a)**. La diferencia va de 2.383 a 3.091 m³ por pozo, entre el 18 y el 24 % del MAE de la referencia, que es 13.087 m³. Con los modelos que usan semillas, la diferencia es significativa en las cinco semillas [V]. El **modelo principal**, la referencia (a), queda así por detrás de los diez modelos de aprendizaje. El **modelo secundario**, TabPFN (a), tiene un MAE de 10.488 m³, 2.599 m³ menos que la referencia, con un IC 95 % de [−3.591; −1.683] [V].

Ese resultado **no cambia la elección de la etapa 8**: la regla se aplicó con la validación 2023 y la prueba no se usa para elegir (diseño §10, paso 5, y la regla especial del proyecto). Qué significa esto para el prototipo es una decisión pendiente que se discute en la §7.

## 2. Cómo se corrió

La prueba se corrió una sola vez, con un protocolo que deja constancia de cada paso:

1. **Configuración verificada.** `src/09_prueba.py` no elige nada: lee `config/08_modelo_final.json` (SHA-256 `c13a7173…`) y verifica la huella de la tabla de pozos (`ea6b1ec6…`) antes de usarlas.
2. **Ensayo.** El mismo código entrenó con 2016–2022 y evaluó en 2023. Reprodujo los MAE de validación de la etapa 8 en los doce candidatos, con una diferencia de 0,00 m³ en todos. Corrió en Colab, con las mismas versiones de la etapa 8 (scikit-learn 1.6.1, LightGBM 4.6.0, TabPFN 10.2.0 y TabICL 2.2.0, en una GPU Tesla T4) [V]. En el entorno de Claude, la referencia, Ridge y el bootstrap también coincidieron exactamente.
3. **Apertura.** Después de revisar el ensayo, Lucila confirmó la apertura [D]. El script reentrenó los doce candidatos con los 987 pozos de 2016–2023, con las semillas 0 a 4 en los modelos que las usan, y predijo los 619 pozos **antes** de leer su Q12. Recién entonces leyó los observados y dejó el sello `resultados/prueba/09_apertura.json`. Ese archivo registra la fecha de apertura (20/11/2026 a las 12:26, hora de Argentina), las huellas de la configuración, de la tabla y de las predicciones (`d982059c…`) y las versiones. No hubo aperturas anteriores ni reejecuciones [V].
4. **Verificación independiente.** Claude recalculó desde `predicciones.csv` los MAE de los doce candidatos, el bootstrap de TabPFN (a) frente a la referencia (−2.599 [−3.591; −1.683]) y la predicción de la referencia para el pozo 164860, del área El Trapial Este: es la mediana de los 12 pozos del área en 2016–2023, 23.362,70 m³. Todo coincide con lo que guardó el script [V].

Los observados de `predicciones.csv` coinciden con `tabla_pozos.csv`. La referencia se recalculó con 2016–2023: 126 de los 619 pozos (20 %) quedan en áreas con menos de 5 pozos y se resuelven con la mediana general, 33.822,83 m³. En la validación eran 17 de 232 (7 %) [V].

## 3. Resultado principal: P1

| Candidato | MAE 2024–2025 (m³) | Desvío entre semillas | Diferencia con la referencia (a) | IC 95 % (bootstrap por PAD) | ¿Significativa? |
|---|---|---|---|---|---|
| **Referencia (a), principal** | **13.087** | — | — | — | — |
| Referencia (b) | 13.314 | — | +227 | [−1.261; +1.698] | no |
| Ridge (a) | 11.915 | — | −1.173 | [−2.535; +188] | no |
| Ridge (b) | 10.647 | — | −2.441 | [−3.621; −1.260] | sí |
| Random Forest (a) | 10.481 | 49 | −2.606 | [−3.514; −1.675] | sí (5/5 semillas) |
| Random Forest (b) | 9.996 | 31 | −3.091 | [−4.115; −2.081] | sí (5/5) |
| LightGBM (a) | 10.407 | 79 | −2.680 | [−3.620; −1.724] | sí (5/5) |
| LightGBM (b) | 10.259 | 46 | −2.829 | [−3.819; −1.826] | sí (5/5) |
| **TabPFN (a), secundario** | **10.488** | 49 | **−2.599** | **[−3.591; −1.683]** | **sí (5/5)** |
| TabPFN (b) | 10.332 | 95 | −2.755 | [−3.833; −1.687] | sí (5/5) |
| TabICL (a) | 10.593 | 45 | −2.495 | [−3.537; −1.510] | sí (5/5) |
| TabICL (b) | 10.704 | 86 | −2.383 | [−3.354; −1.413] | sí (5/5) |

El bootstrap usa 153 PAD, 2000 réplicas y la semilla 2026. Las doce comparaciones no se corrigen por multiplicidad, como fija el diseño (§9). Archivos: `09_metricas.csv` y `09_bootstrap_vs_referencia.csv`.

![P1: MAE de los doce candidatos en la prueba y diferencia con la referencia (a) (figura de defensa F15)](../resultados/prueba/09_candidatos.png)

**Lectura.** A la izquierda, el error medio de cada candidato en los 619 pozos de prueba. A la derecha, cuánto más chico (a la izquierda del 0) o más grande es ese error que el de la referencia, con su intervalo. Nueve de los once intervalos quedan enteros a la izquierda del cero: esos modelos le ganan a la curva tipo simple con una diferencia que no se explica por el azar de qué PAD tocaron. Solo la referencia (b) y Ridge (a) cruzan el cero. Los nueve modelos ganadores quedan muy juntos, entre 10,0 y 10,7 mil m³. Ninguno se despega claramente de los demás: con los mismos datos, modelos muy distintos llegan casi al mismo error.

**El R² sigue siendo bajo.** Va de −0,19 en la referencia (a) a 0,18 en Random Forest (b) (`09_metricas.csv`). Aun el mejor modelo explica poco de la diferencia entre pozos: el error irreducible es grande, porque faltan variables geológicas (M4, Parte 1, y §7 de la etapa 8). Que el aprendizaje automático le gane a la curva tipo no quiere decir que la predicción por pozo sea precisa. El error típico sigue rondando el 20 % del Q12 (mediana del error relativo entre 0,20 y 0,24 en los modelos de aprendizaje).

## 4. Por año

| Candidato | MAE 2023 (validación) | MAE 2024 | MAE 2025 | Sesgo 2024 | Sesgo 2025 |
|---|---|---|---|---|---|
| Referencia (a) | 10.698 | 11.110 | 14.853 | −828 | −4.199 |
| Ridge (b) | 10.210 | 9.533 | 11.641 | +2.530 | +3.538 |
| Random Forest (b) | 10.026 | 8.989 | 10.895 | +955 | +825 |
| TabPFN (a) | 9.477 | 9.457 | 11.410 | +382 | −1.087 |
| TabICL (a) | 9.447 | 9.571 | 11.505 | +381 | +91 |

Valores en m³. 2024 tiene 292 pozos y 2025 tiene 327. La columna de 2023 sale de la etapa 8, con modelos entrenados en 2016–2022. Las de 2024 y 2025 salen de modelos entrenados con 2016–2023. Todos los candidatos están en `09_metricas.csv`.

![MAE de los doce candidatos por año](../resultados/prueba/09_mae_por_periodo.png)

**Lectura.** El error de todos los modelos sube en 2025. La referencia (a) es la que más empeora: pasa de 11,1 mil m³ en 2024 a 14,9 mil m³ en 2025. En 2024 la diferencia con TabPFN (a) es de 1,7 mil m³; en 2025, de 3,4 mil m³. Por eso la ventaja de los modelos de aprendizaje viene sobre todo de 2025, aunque también es significativa en 2024 en los nueve modelos que ganan en el total (`09_bootstrap_vs_referencia.csv`, filas por año) [V].

![Sesgo medio por año](../resultados/prueba/09_sesgo_por_anio.png)

**Lectura.** En la validación 2023, todos los modelos de aprendizaje sobrestimaban, entre +2,7 y +6,6 mil m³ (barras grises). En la prueba, los modelos de árboles y los fundacionales quedan cerca de cero, entre −1,8 y +1,5 mil m³. Ridge y la referencia (b) siguen sobrestimando, y la referencia (a) subestima cada vez más: −4,2 mil m³ en 2025. Una explicación posible [S] es que los modelos de prueba ya incluyen 2023 en el entrenamiento, con la productividad por metro más baja de los últimos años, y que la mediana por área no sigue el aumento de la rama: los pozos de 2025 son más largos que los típicos de su área. El análisis corresponde a la etapa 10.

## 5. P2: producción por metro de rama

![P2: formas (a) y (b) en todos los pozos y en ramas mayores que 3143 m](../resultados/prueba/09_p2_forma_b_vs_a.png)

| Modelo | Todos (a) → (b) | IC de (b) − (a) | Rama > 3143 m (a) → (b) | IC de (b) − (a) |
|---|---|---|---|---|
| Referencia | 13.087 → 13.314 | [−1.261; +1.698] | 15.107 → 14.667 | [−3.633; +2.908] |
| Ridge | 11.915 → 10.647 | **[−1.848; −782]** | 14.100 → 11.185 | **[−4.263; −1.786]** |
| Random Forest | 10.481 → 9.996 | **[−865; −127]** | 10.905 → 10.625 | [−1.020; +440] |
| LightGBM | 10.407 → 10.259 | [−395; +107] | 11.260 → 11.121 | [−686; +477] |
| TabPFN | 10.488 → 10.332 | [−487; +179] | 11.245 → 10.985 | [−956; +458] |
| TabICL | 10.593 → 10.704 | [−118; +343] | 11.356 → 11.146 | [−666; +258] |

Valores en m³. Los pozos con rama mayor que 3143 m son 227. En negrita, las diferencias significativas. Archivo: `09_p2_forma_b_vs_a.csv`.

**Lectura.** La prueba repite lo que se vio en la validación. Predecir por metro de rama ayuda claramente a Ridge, un modelo rígido, en todos los pozos y sobre todo en las ramas largas: baja el error de 14,1 a 11,2 mil m³. En los modelos flexibles el cambio es chico: solo Random Forest es significativo en el total (−485 m³), y en las ramas largas no lo es ninguno. Ridge, que no es flexible, también mejora de forma significativa en el total (tabla). En la referencia, la forma (b) no mejora: en el total empeora levemente, y en las ramas largas pasa de subestimar (−10,0 mil m³) a sobrestimar (+9,6 mil m³) (`09_subconjuntos.csv`). La respuesta a P2 es entonces que la forma por metro sirve cuando el modelo no puede aprender solo la relación con la rama; con modelos flexibles no hace falta [V]. El análisis de los 9 pozos con rama mayor que la máxima de entrenamiento (4477 m) se hace en la etapa 10.

## 6. Subconjuntos fijos

| Subconjunto | n | Referencia (a) | TabPFN (a) | Rango de los otros modelos de aprendizaje (sin Ridge (a)) |
|---|---|---|---|---|
| YPF | 374 | 12.586 | 9.120 | 8.999 a 10.147 |
| Resto de operadoras | 245 | 13.854 | 12.577 | 11.265 a 12.935 |
| Rama > 3143 m | 227 | 15.107 | 11.245 | 10.625 a 11.356 |
| Con arranque irregular | 3 | 21.546 | 38.178 | 33.195 a 40.218 |
| Con mes imputado | 16 | 13.016 | 12.918 | 12.092 a 14.596 |

MAE en m³. Archivo: `09_subconjuntos.csv`.

**Lectura.** La ventaja de los modelos de aprendizaje es mayor en YPF (entre 2,4 y 3,6 mil m³) que en el resto de las operadoras (entre 0,9 y 2,6 mil m³). Es el mismo sesgo que en la validación: los modelos aprenden mejor la operadora que más pozos aporta (YPF es el 62 % de la población). Los 3 pozos con arranque irregular, que estuvieron parados varios meses, quedan muy sobrestimados por todos los modelos de aprendizaje, como era de esperar: al terminar el pozo nadie sabe que va a parar. La adenda 01 los saca del ajuste, pero los sigue evaluando. Los 16 pozos con mes imputado (Shell, 2024-09) no muestran un error distinto del resto [V].

## 7. Cómo se lee frente a la selección de la etapa 8

La regla de selección eligió la referencia (a) porque, en 2023, ningún candidato le ganaba de forma significativa. En la prueba, nueve de los once le ganan de forma significativa (y diez tienen menor MAE). **No es una contradicción del protocolo, sino una de las cosas que el protocolo permite ver**: la selección se hizo con la información disponible antes de la prueba, y la prueba mide lo que pasa después. Hay tres diferencias entre la validación y la prueba que ayudan a entenderlo [S]:

1. **Tamaño.** La validación tenía 232 pozos en 63 PAD y la prueba tiene 619 en 153. Con más PAD, el intervalo bootstrap es más angosto. En 2023 las ventajas de los modelos de aprendizaje ya existían (entre −0,4 y −1,25 mil m³), pero no alcanzaban para descartar el cero.
2. **La referencia empeora más que los modelos.** Su MAE sube de 10,7 mil m³ (2023) a 13,1 mil m³ (2024–2025) y llega a 14,9 mil en 2025. Los modelos de aprendizaje suben menos.
3. **Más pozos fuera de las áreas conocidas.** En la prueba, el 20 % de los pozos cae en áreas con menos de 5 pozos y recibe la mediana general; en la validación era el 7 %.

**Qué no se hace.** No se cambia el modelo elegido ni se recalcula la regla con la prueba. Hacerlo usaría la prueba para elegir y dejaría el error informado optimista: es la misma lógica por la que en clase se separa el conjunto de prueba (M4, Parte 3). En el informe se presentan las dos cosas: la regla, escrita antes de entrenar, eligió la referencia, y la prueba mostró que los modelos de aprendizaje la superan en pozos futuros.

**Decisión pendiente para la etapa 11 (no se toma acá).** El prototipo y el chatbot iban a usar el modelo elegido, la referencia (a). Usar en su lugar un modelo de aprendizaje, por ejemplo el secundario, TabPFN (a), sería una decisión tomada después de ver la prueba. No cambia ninguna cifra de esta etapa, pero tiene que discutirse con el tutor y, si se adopta, declararse en el informe como posterior a la prueba. Queda anotada en los pendientes.

## 8. Relación con la Diplomatura

| Concepto | Dónde aparece |
|---|---|
| Error de prueba como variable aleatoria (M4, Parte 3) | §3: el bootstrap por PAD da un intervalo, no un número; §7: con más PAD, el intervalo es más angosto |
| Conjunto de prueba separado y usado una vez (M4, Parte 3) | §2: apertura única con sello; §7: la prueba no cambia la elección |
| Valor de la información frente a una decisión sin modelo (M4) | §3: los modelos bajan el error en un 18 a 24 % frente a la curva tipo |
| Error irreducible (M4, Parte 1) | §3: R² de 0,18 como máximo; nueve modelos distintos en la misma banda |
| Flexibilidad frente a rigidez (M4, Parte 1) | §5: la forma por metro ayuda a Ridge y no a los modelos flexibles |
| *Distributional shift* (M2, bloque 5) | §4: el error de todos los modelos sube en 2025 |
| Sesgos (M2) | §6: todos aciertan mejor en YPF |

## 9. Condición para avanzar

La tabla de la §3 responde P1: con partición temporal, los modelos de aprendizaje reducen el error entre un 18 y un 24 % frente a la mediana por área en los pozos de 2024–2025, una diferencia significativa en nueve de los once candidatos. Ridge (a) baja el error un 9 %, pero esa diferencia no es significativa.

## 10. Pendientes para las etapas siguientes

- **Etapa 10:**
  - predicho frente a observado por año;
  - sesgo por año, con la subestimación creciente de la referencia (a) en 2025;
  - error según la rama, con los 9 pozos de más de 4477 m;
  - error por operadora, YPF frente al resto;
  - error de los 126 pozos resueltos por respaldo frente al resto;
  - importancia por permutación del modelo secundario;
  - partición aleatoria de 2016–2023 frente a la temporal;
  - P3, si hay tiempo.
- **Etapa 11:** decidir con el tutor qué modelo usan el prototipo y el chatbot (§7) y declarar la decisión. El modelo final se reentrena con 2016–2025 sin elegir nada nuevo. Si es TabPFN (a), usa cinco semillas.
- **Informe:** presentar el resultado de la §7 sin esconder ninguna de las dos partes. Declarar que la prueba se abrió el 20/11/2026, antes del bloque previsto en el plan (30/11 al 5/12), con el ensayo aprobado.

## 11. Archivos de la etapa

- Código: `src/09_prueba.py` y `src/figuras_entregables/e09_prueba.py`.
- Notebook de Colab: `notebooks/09_prueba_colab.ipynb`. Zip de entrada: `colab/etapa9_colab.zip`. Resultados: `colab/resultados_etapa9.zip`.
- Prueba: `resultados/prueba/predicciones.csv` (12 candidatos × semillas × 619 pozos), `09_metricas.csv`, `09_metricas_por_semilla.csv`, `09_bootstrap_vs_referencia.csv`, `09_p2_forma_b_vs_a.csv`, `09_subconjuntos.csv`, `09_resumen.json`, `09_apertura.json`, `09_prueba_salida_colab.txt` y los gráficos `09_*.png`.
- Ensayo: `resultados/prueba_ensayo/`, con `09_ensayo_vs_etapa8.csv` y `09_ensayo.json`. Verificación en el entorno de Claude: `resultados/verificacion/09_ensayo_entorno_claude/`.
- Figura de defensa: `informe/figuras/F15_prueba_candidatos.png`.
