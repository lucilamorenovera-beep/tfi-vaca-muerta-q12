---
title: "Etapa 6 · Ridge y evaluación en validación 2023"
subtitle: "TFI · Producción de petróleo del primer año (Q12) de pozos horizontales nuevos de Vaca Muerta"
---

**Universidad Nacional de Cuyo · Facultad de Ingeniería · Diplomatura de Posgrado en Inteligencia Artificial**

**Estudiante:** Lucila Moreno · **Tutor:** Reynier Leyva La O · **Fecha:** 13 de noviembre de 2026

> **Declaración de uso de IA generativa (consigna §8).** Este documento, el script `src/06_ridge.py`, los gráficos y los archivos `ridge_*` de `resultados/validacion/` fueron generados con IA generativa (Claude, Anthropic). Se trabajó sobre `datos/procesados/tabla_pozos.csv`, con la huella SHA-256 verificada antes de leer, y con las reglas del diseño congelado (etapa 3) y su adenda 01. El procedimiento y las cifras se verificaron el 16/11/2026 en la computadora de trabajo, con el registro correspondiente en `ESTADO_ETAPAS.md`; la estudiante es responsable de su pertinencia. **Figuras agregadas el 16/11/2026** (generadas con IA con `src/figuras_entregables/`, a pedido de la estudiante): no cambian ninguna cifra, regla ni decisión de la etapa.

**Marcas:** [V] verificado con los datos; [S] supuesto o criterio propio; [D] decisión de la estudiante.

## 1. Objetivo y resultado en una línea

El objetivo es entrenar el primer modelo de aprendizaje automático, Ridge sobre log(Q12) (forma a), dentro de un pipeline que se ajusta solo con el entrenamiento, y compararlo con la referencia por área en validación 2023.

**Resultado [V]:** Ridge da un **MAE de 11.272 m³**, contra **10.698 m³** de la referencia, es decir, 574 m³ peor. La diferencia **no es significativa**: el IC 95 % del bootstrap por PAD va de −1.501 a +2.640 m³. Ridge acierta mejor al pozo típico (su error relativo mediano es 19,7 %, contra 24,7 % de la referencia), pero **sobrestima 2023** en promedio en +6.605 m³, y eso pesa en el MAE.

## 2. El pipeline (cómo se explica en la defensa)

El pipeline es la cadena de pasos que convierte una fila de la tabla en una predicción. Se arma con `Pipeline` y `ColumnTransformer` de scikit-learn, el mismo flujo `.fit()` / `.predict()` de M4, Parte 2. La regla central es que **todo lo que «aprende» algo de los datos se ajusta con `.fit()` sobre el entrenamiento**, y después se aplica sin cambios a validación.

| Paso | Qué hace | Qué aprende del entrenamiento | Diplomatura |
|---|---|---|---|
| 0. Selección por nombre | Toma 11 numéricas (coordenadas, rama, etapas, arena, agua, presión, las tres intensidades por metro y el año) y 3 categóricas (área, operadora, tipo de terminación). Las columnas de trazabilidad y las banderas quedan afuera; un `assert` lo controla | — | Fuga de información (M2) |
| 1. Agrupar en «otras» | Una categoría con menos de 10 pozos en el entrenamiento del ajuste, o que no aparece en él, pasa a «otras» (diseño §4.3) | qué categorías llegan a 10 | M4, Parte 1 |
| 2. Imputar | Rellena faltantes numéricos con la mediana del entrenamiento (como mucho 2 por variable) | las medianas | M3, limpieza |
| 3. Estandarizar | `StandardScaler`: resta la media y divide por el desvío | medias y desvíos | M4, normalización |
| 4. One-hot | Una columna 0/1 por categoría | la lista de categorías | M4, Parte 1 |
| 5. Ridge | Regresión lineal con penalización L2 sobre log(Q12); predice exp(·) | coeficientes | M4, regularización |

![Pipeline común y qué aprende cada paso](../resultados/diseno/03_pipeline.png)

**Lectura [V].** El diagrama sigue el orden de la tabla anterior. Los pozos de ajuste son 2016–2022 (en los pliegues, 2016–2020 o 2016–2021), sin los 8 con `arranque_irregular` (adenda 01). Pasan por la selección por nombre y se separan en numéricas (imputación y `StandardScaler`) y categóricas («otras» y one-hot) antes de llegar a Ridge. Todo lo que aparece en «Qué aprende cada paso» se calcula en `.fit()` solo con esos pozos. Validación pasa únicamente por `.predict()`, que aplica lo aprendido sin recalcular nada; eso es lo que exige la condición para avanzar (§6). La figura es la misma del anexo 03c (§4), que también muestra Random Forest y LightGBM.

**Por qué Ridge necesita estandarizar.** La penalización L2 castiga el tamaño de los coeficientes. Sin escalar, una variable en toneladas (arena, del orden de 10.000) y otra en grados (longitud, del orden de 0,1) tendrían coeficientes de tamaños muy distintos solo por la unidad, y la penalización no sería pareja. Las columnas one-hot quedan en 0/1 sin escalar, que es la práctica habitual [S].

**Por qué el `.fit()` va solo con el entrenamiento.** Si las medianas de imputación o las medias del escalado se calcularan con validación, el modelo usaría información de 2023 para predecir 2023. Es una fuga chica, pero es fuga.

**Adenda 01 [D].** Los 8 pozos de entrenamiento con `arranque_irregular` no se usan para ajustar, pero se siguen evaluando. Ver `03_diseno_congelado_adenda_01.md` y el §5.

## 3. Elección de `alpha` (hiperparámetro)

`alpha` controla cuánto se encogen los coeficientes. Con un `alpha` chico, el modelo se parece a la regresión lineal común: más flexible, con riesgo de sobreajuste. Con un `alpha` grande, los coeficientes se acercan a 0 y el modelo predice casi siempre el promedio: más sesgo y menos varianza. Es el equilibrio sesgo-varianza de M4.

Se usaron los dos pliegues del diseño (§6.3). En ninguno participa 2023:

| `alpha` | MAE pliegue A (2016–20 → 2021, 171 pozos) | MAE pliegue B (2016–21 → 2022, 200 pozos) | Promedio |
|---:|---:|---:|---:|
| 0,1 | 9.062 | 11.460 | 10.261 |
| 1 | 8.354 | 11.507 | 9.930 |
| 10 | 7.977 | 11.526 | 9.752 |
| **100** | **7.951** | **10.822** | **9.386** ← elegido |
| 1000 | 9.904 | 10.100 | 10.002 |

[V] Los valores están en m³. La curva tiene forma de U: 0,1 y 1000 son peores que 100. El valor elegido no queda en un extremo de la lista, así que la lista alcanzó.

![Curva de alpha en los pliegues internos](../resultados/validacion/06_curva_alpha.png)

**Lectura [V].** Cada pliegue tiene su propia forma, pero el promedio, que es el criterio de elección, baja hasta α = 100 y vuelve a subir en 1000. A la izquierda el modelo tiene poca regularización y más varianza; a la derecha, los coeficientes se encogen tanto que el modelo pierde información (más sesgo). Los dos pliegues dan errores de nivel distinto (2022 es más difícil que 2021), por eso se promedian.

## 4. Resultados en validación 2023 [V]

### 4.1 Tabla principal

| Métrica | Referencia por área (a) | Ridge (a), α = 100 |
|---|---:|---:|
| Pozos | 232 | 232 |
| **MAE (m³)** | **10.698** | **11.272** |
| Error absoluto mediano (m³) | 8.978 | **7.885** |
| Error relativo mediano | 24,7 % | **19,7 %** |
| Sesgo medio (m³) | −3.025 | +6.605 |
| R² | −0,033 | −0,171 |

![Validación 2023: predicho frente a observado](../resultados/validacion/06_predicho_vs_observado.png)

**Lectura [V].** Los puntos de Ridge quedan repartidos a ambos lados de la diagonal, con más nube por encima: ahí se ve la sobrestimación de 2023. La referencia aparece en bandas horizontales, una por área, lejos de la diagonal. El gráfico deja ver que Ridge acierta mejor al pozo típico (error absoluto mediano 7.885 m³ frente a 8.978 m³), aunque su MAE sea mayor por los pozos que sobrestima.

![Error de Ridge frente al de la referencia](../resultados/validacion/06_error_ridge_vs_referencia.png)

**Lectura [V].** La distribución del error de Ridge (línea violeta) está más concentrada cerca del cero que la de la referencia en el centro, lo que explica su menor error absoluto mediano, pero está corrida hacia la derecha: Ridge sobrestima. La referencia se corre hacia la izquierda: subestima. Por eso los dos MAE quedan parecidos aunque los errores vayan en sentidos opuestos (§4.3).

**Bootstrap por PAD** (2000 réplicas, 63 PAD, semilla 2026): MAE(Ridge) − MAE(referencia) = +574 m³, con IC 95 % [−1.501; +2.640]. **No es significativa** porque el intervalo contiene el 0.

![Distribución bootstrap de la diferencia de MAE](../resultados/validacion/06_bootstrap_diferencia.png)

**Lectura [V].** Cada barra cuenta réplicas del bootstrap: en cada una se sortean 63 PAD con reposición y se recalcula la diferencia de MAE. La diferencia observada (+574 m³) está cerca del centro, pero el 30 % de las réplicas cae por debajo de 0, es decir, con Ridge mejor que la referencia. Con estos datos no se puede afirmar que uno sea mejor que el otro. El gráfico se reconstruyó con la misma función y la misma semilla que `src/06_ridge.py` y reproduce el intervalo [−1.501; +2.640].

**Error de entrenamiento frente a error de validación (M4, sobreajuste).** En los 747 pozos de ajuste, el MAE es 8.164 m³ y el R² 0,54. En validación, el MAE es 11.272 m³. La diferencia no indica sobreajuste clásico: Ridge con α = 100 es un modelo muy restringido. Indica que **2023 se parece menos al entrenamiento que el entrenamiento a sí mismo**, que es el *distributional shift* de M2 (sección 4.3).

### 4.2 Subconjuntos fijos del diseño (§7)

| Subconjunto | Pozos | MAE referencia | MAE Ridge | Sesgo referencia | Sesgo Ridge |
|---|---:|---:|---:|---:|---:|
| Rama > 3143 m | 36 | 15.916 | **14.850** | −14.429 | +13.956 |
| Rama ≤ 3143 m | 196 | **9.740** | 10.615 | −931 | +5.255 |
| YPF | 130 | **9.769** | 9.933 | −4.455 | +7.097 |
| Resto de operadoras | 102 | **11.883** | 12.979 | −1.204 | +5.977 |
| Sin `arranque_irregular` | 231 | **10.655** | 11.228 | −3.129 | +6.541 |
| Con `arranque_irregular` | 1 | 20.812 | 21.459 | — | — |
| Sin mes imputado | 218 | **10.988** | 11.362 | −3.428 | +6.574 |
| Con mes imputado (Shell, 2024-09) | 14 | **6.185** | 9.873 | +3.238 | +7.078 |

En negrita está el menor MAE de cada fila. Estos subconjuntos se informan, pero **no cambian la selección**.

- **MAE con y sin `arranque_irregular`** (pendiente de la etapa 4): 11.272 m³ con todos y 11.228 m³ sin el único pozo con la bandera. La diferencia es mínima porque en 2023 hay un solo pozo con arranque irregular.
- **Ramas largas (anticipo de P2).** En los 36 pozos de rama larga, la referencia subestima mucho (−14.429 m³), porque predice la mediana del área sin mirar la rama. Ridge sí usa la rama y ahí la supera, aunque se pasa hacia arriba (+13.956 m³). P2 se responde en la etapa 8.

![MAE por subconjunto](../resultados/validacion/06_mae_por_subconjunto.png)

**Lectura [V].** Ridge tiene un MAE menor que la referencia solo en las ramas largas (14.850 frente a 15.916 m³). En los demás subconjuntos con muchos pozos la referencia es algo mejor. Las filas con 1 y 14 pozos se muestran por completitud, pero sus diferencias no son interpretables.

### 4.3 Interpretación: por qué Ridge sobrestima 2023 [S]

Ridge predice de más en el 67 % de los pozos de 2023 (155 de 232) [V]. Dos causas probables, que se analizan en la etapa 10:

1. **La productividad por metro bajó en 2023.** El Q12 por metro sube hasta 2020 y baja después (16,6 → 14,4 m³/m en 2023, etapa 4 §8). Ridge aprendió con 2016–2022 que «más rama, más arena y año más reciente» dan más petróleo, y extrapola esa relación a 2023, cuando las ramas son más largas pero rinden menos por metro.
2. **El año entra como tendencia lineal.** Su coeficiente es +4,5 % por desvío estándar del año, que en el entrenamiento son unos dos años (desvío 1,98), es decir cerca de un 2,3 % por año calendario. Ridge proyecta hacia 2023 una mejora que ese año no ocurrió.

La referencia tiene el problema opuesto: no usa el diseño y subestima. Los dos MAE quedan parecidos, pero por errores de distinto signo y magnitud, no porque los modelos se equivoquen igual.

### 4.4 Qué aprendió Ridge (interpretabilidad, M4)

Los coeficientes están en escala log y sobre las variables estandarizadas. El efecto % aproximado se calcula como exp(coef) − 1, por cada desvío estándar de la variable o por pertenecer a la categoría. Los más grandes [V] (`ridge_coeficientes.csv`), ordenados por magnitud absoluta del efecto, son:

| Variable | Efecto aproximado |
|---|---:|
| Rama | +12,4 % por desvío estándar |
| Operadora Pan American Energy | −8,4 % |
| Área Bandurria Centro | −7,5 % |
| Longitud (oeste → este) | +6,9 % por desvío estándar |
| Agua total | +6,5 % por desvío estándar |
| Etapas | +6,4 % por desvío estándar |
| Área Loma Campana | +6,1 % |
| Arena total | +5,8 % por desvío estándar |
| Área agrupada en «otras» | −5,8 % |
| Presión máxima | +5,4 % por desvío estándar |
| Etapas por 1000 m | −5,0 % por desvío estándar |
| Año | +4,5 % por desvío estándar |

**Cuidado al leerlos.** Son asociaciones, no efectos causales. Las variables de diseño están muy correlacionadas entre sí (rama, etapas, arena y agua crecen juntas), y Ridge reparte el peso entre ellas. El signo negativo de «etapas por 1000 m» no quiere decir que más etapas reduzcan la producción. **El TFI no optimiza diseños** (consigna de ética, etapa 11).

![Coeficientes de Ridge](../resultados/validacion/06_coeficientes.png)

**Lectura [V].** La rama tiene el coeficiente más grande y positivo. Le siguen variables de diseño (agua, etapas, arena, presión) con efectos parecidos entre sí, que es lo esperable cuando están correlacionadas: la regularización reparte el peso entre ellas (etapa 4, matriz de correlación). Los coeficientes de categorías comparan contra el promedio y dependen de qué otras variables ya explican esa diferencia.

### 4.5 Categorías agrupadas en «otras» [V]

Ajuste con 2016–2022:

- **Operadora:** 5 categorías (Chevron, Tecpetrol, Total Austral, Americas Petrogas y Pampa Energía). Quedan 14 pozos de validación en «otras».
- **Área:** 19 categorías. Quedan 30 pozos de validación en «otras», contando las 4 áreas nuevas de 2023.
- **Tipo de terminación:** ninguna. «Camisas deslizables» llega a 10 pozos de entrenamiento. El diseño (§4.3) decía que «probablemente» iba a quedar en «otras», y no fue así.

## 5. Revisión pendiente: residuos en log y pozos de producción muy baja

La etapa 4 dejó planteado que log(Q12) tiene una cola larga a la izquierda. Lo que se encontró [V]:

- En la escala log, los 10 pozos de Q12 más bajo (93 a 4.557 m³, todos de 2017 a 2019, 5 con la bandera) tienen residuos de −0,9 a −5,3, cuando el resto está casi todo entre −1 y +1 (`06_residuos_log_entrenamiento.png`). Con el diseño original concentraban el **39,1 %** de la suma de residuos al cuadrado en log, y solo el **2,4 %** del error absoluto en m³. Con el ajuste vigente (adenda 01), que es el que guarda `ridge_resumen.json`, el peso en log es 44,7 %.
- **¿El `alpha` quedó distorsionado?** No. Con todos los pozos, sin los de arranque irregular o sin los 10 más bajos, se elige siempre α = 100.
- **¿Afecta el ajuste?** Sí. En los pliegues, sacar del ajuste los 8 pozos con `arranque_irregular` baja el MAE promedio de 10.031 a 9.386 m³.

![Residuos de Ridge en el entrenamiento, escala log](../resultados/validacion/06_residuos_log_entrenamiento.png)

**Lectura [V].** Cada punto es un pozo de entrenamiento 2016–2022 (755, incluidos los 8 excluidos del ajuste), con el modelo vigente. Casi todos los residuos están entre −1 y +1, sin forma de embudo. Los 10 pozos de Q12 más bajo (los círculos) quedan aislados abajo, entre −0,9 y −5,3: el modelo les predice una producción normal porque su caída no se explica con las entradas (es parte de ε). Al elevarlos al cuadrado en escala log pesan mucho, y por eso se revisó si distorsionaban el ajuste.

Con esa evidencia se propuso el cambio usando el aviso de cambio en una etapa terminada, y la estudiante lo aprobó: es la **adenda 01**. Comparación completa (`ridge_sensibilidad_resumen.csv`):

| Variante del ajuste | Pozos excluidos del ajuste | α | MAE pliegues | MAE validación |
|---|---:|---:|---:|---:|
| **Vigente (adenda 01)** | 8 | 100 | 9.386 | 11.272 |
| Diseño original | 0 | 100 | 10.031 | 11.389 |
| Sin los 10 pozos más bajos (descartada: corte arbitrario) | 10 | 100 | 9.159 | 10.936 |

**Transparencia.** El MAE de validación de la variante original (11.389 m³) ya se había visto cuando se propuso el cambio. La decisión se basó en los pliegues y en una bandera definida en la auditoría, y se declara en el informe (adenda §4).

![Sensibilidad a la adenda 01](../resultados/validacion/06_sensibilidad_adenda.png)

**Lectura [V].** En los pliegues, que es donde se decide, la adenda baja el MAE de 10.031 a 9.386 m³. En validación, que solo se informa, la mejora es menor (de 11.389 a 11.272 m³). La variante sin los 10 pozos más bajos da números algo mejores en los dos paneles, pero se descartó porque el corte en 10 es arbitrario; la bandera `arranque_irregular` estaba definida desde la auditoría.

## 6. Condición para avanzar

> «Ninguna transformación se ajustó con datos de validación o prueba.»

Se cumple. Lo garantiza la estructura del script [V]:

1. **La prueba se descarta al leer.** Apenas se carga la tabla, se quedan solo las filas de entrenamiento y validación, y un `assert` controla que el año máximo sea 2023.
2. **El preprocesamiento vive dentro del `Pipeline`.** La agrupación «otras», las medianas de imputación, las medias y desvíos del escalado y la lista de categorías del one-hot se calculan en `.fit()`.
3. **`.fit()` se llama solo con entrenamiento.** Se llama con 2016–2020 y 2016–2021 en los pliegues, y con 2016–2022 en el modelo final. Validación solo pasa por `.predict()`.
4. **2023 no interviene en la elección de `alpha`.**
5. **La referencia coincide con la de la etapa 5.** Se lee de `referencia.csv`, y un `assert` verifica que su MAE sea 10.698,30 m³.

## 7. Relación con la Diplomatura

- **M4, Parte 2:** flujo de scikit-learn (`Pipeline`, `.fit()`, `.predict()`).
- **M4, normalización:** se usa `StandardScaler`. `RobustScaler` no hizo falta, porque las reglas de plausibilidad ya sacaron los valores imposibles.
- **M4, regularización y sesgo-varianza:** la curva en U de `alpha`.
- **M4, Parte 3:** elección de hiperparámetros sin usar el conjunto que mide. Se usan pliegues temporales y no k-fold aleatorio.
- **M2, *distributional shift*:** la diferencia entre el error de entrenamiento y el de 2023, y la sobrestimación sistemática.
- **M4, Y = f(X) + ε:** un pozo parado varios meses es parte de ε, porque su causa no está en X.
- **Diferencia con lo visto en clase:** en clase se reportaba RMSE/MSE. Acá la métrica principal es el MAE, y el R² negativo de los dos modelos muestra por qué conviene no basarse en el error cuadrático cuando hay pozos extremos.

## 8. Pendientes para las etapas siguientes

- **Etapa 7:** aplicar la adenda 01 (función `para_ajuste`) en Random Forest y LightGBM, también en sus pliegues. Registrar las versiones de las bibliotecas. En este entorno se usaron scikit-learn 1.9.1, pandas 3.0.5 y numpy 2.5.3; verificar que sean las mismas en la computadora de trabajo. [Verificado el 16/11/2026: en la computadora de trabajo se usaron scikit-learn 1.9.1, pandas 3.1.1 y numpy 2.5.4, y las cifras se reproducen. `ridge_resumen.json` quedó con esas versiones porque esa corrida lo sobrescribió.]
- **Etapa 8:** probar Ridge (b), con Q12 por metro. La sobrestimación de 2023 podría cambiar de signo, porque el rendimiento por metro baja después de 2020.
- **Etapa 10:** analizar la sobrestimación de Ridge por año y el papel del coeficiente del año. Comparar con los árboles, que no extrapolan esa tendencia.
- **Informe:** declarar la adenda 01 como modificación posterior a ver la validación de Ridge (a).

## 9. Archivos de la etapa

```text
vm/
  src/06_ridge.py                                     pipeline, pliegues, validación, bootstrap y gráficos
  documentacion/06_ridge.md                           este documento
  documentacion/03_diseno_congelado_adenda_01.md      adenda al diseño (+ .sha256)
  resultados/validacion/ridge.csv                     predicción y observado por pozo (formato del plan)
  resultados/validacion/ridge_validacion_metricas.csv tabla de validación junto a la referencia
  resultados/validacion/ridge_validacion_subconjuntos.csv
  resultados/validacion/ridge_hiperparametros.csv     MAE por alpha y pliegue
  resultados/validacion/ridge_sensibilidad_*.csv      variantes del ajuste (revisión del log)
  resultados/validacion/ridge_pozos_bajos_entrenamiento.csv
  resultados/validacion/ridge_coeficientes.csv
  resultados/validacion/ridge_resumen.json            métricas, bootstrap, versiones y categorías «otras»
  resultados/validacion/06_predicho_vs_observado.png
  resultados/validacion/06_residuos_log_entrenamiento.png
  resultados/validacion/06_curva_alpha.png               figuras agregadas el 16/11/2026
  resultados/validacion/06_error_ridge_vs_referencia.png   (src/figuras_entregables/e06_ridge.py)
  resultados/validacion/06_bootstrap_diferencia.png
  resultados/validacion/06_mae_por_subconjunto.png
  resultados/validacion/06_coeficientes.png
  resultados/validacion/06_sensibilidad_adenda.png
  informe/figuras/F12_ridge_vs_referencia.png           resumen para la defensa
```
