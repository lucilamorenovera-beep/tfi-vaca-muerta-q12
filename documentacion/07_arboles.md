---
title: "Etapa 7 · Random Forest y LightGBM en validación 2023"
subtitle: "TFI · Producción de petróleo del primer año (Q12) de pozos horizontales nuevos de Vaca Muerta"
---

**Universidad Nacional de Cuyo · Facultad de Ingeniería · Diplomatura de Posgrado en Inteligencia Artificial**

**Estudiante:** Lucila Moreno · **Tutor:** Reynier Leyva La O · **Fecha:** 18 de noviembre de 2026

> **Declaración de uso de IA generativa (consigna §8).** Este documento, los scripts `src/07_comun.py`, `src/07_random_forest.py`, `src/07_lightgbm.py`, `src/07_comparacion.py` y `src/figuras_entregables/e07_arboles.py`, los notebooks `notebooks/07_random_forest_colab.ipynb` y `07_lightgbm_colab.ipynb`, los gráficos y los archivos `random_forest*`, `lightgbm*` y `07_*` de `resultados/validacion/` fueron generados con IA generativa (Claude, Anthropic). Los dos modelos los ejecutó la estudiante en Google Colab el 18/11/2026, sin modificar el código. Se trabajó sobre `datos/procesados/tabla_pozos.csv`, con la huella SHA-256 verificada antes de leer, y con las reglas del diseño congelado (versión 2) y su adenda 01. El documento y los scripts fueron revisados además por OpenCode (modelo Hy4 Flash, versión gratuita), coordinado con Herdr, que recalculó las cifras en otro entorno (§7). La estudiante es responsable de su pertinencia.

**Marcas:** [V] verificado con los datos; [S] supuesto o criterio propio; [D] decisión de la estudiante.

## 1. Objetivo y resultado en una línea

El objetivo es evaluar dos modelos no lineales, Random Forest y LightGBM, con las mismas entradas, el mismo pipeline y la misma validación 2023 que Ridge, y armar la tabla de validación de los cuatro modelos con el objetivo directo log(Q12) (forma a).

**Resultado [V]:** Random Forest da un **MAE de 9.994 m³** y LightGBM **10.205 m³** (promedio de 5 semillas), contra **10.698 m³** de la referencia por área y **11.272 m³** de Ridge. Los dos árboles mejoran a la referencia en unos 500 a 700 m³, pero **ninguna de esas diferencias es significativa** según el bootstrap por PAD, ni con el promedio ni con ninguna semilla por separado. Random Forest sí es significativamente mejor que Ridge (−1.278 m³, IC 95 % [−2.479; −100]). La ventaja más clara de los árboles está en las ramas largas (> 3143 m): 10.446 m³ (RF) y 11.748 m³ (LightGBM), contra 15.916 m³ de la referencia.

La elección formal del modelo **no se hace en esta etapa**: corresponde a la etapa 8, cuando se sumen las versiones por metro de rama (forma b).

## 2. Los dos modelos (cómo se explica en la defensa)

Los dos son conjuntos de **árboles de regresión** (M4, Parte 4). Un árbol parte los pozos con preguntas del tipo «¿la rama es mayor que 2400 m?» y predice, en cada hoja, el promedio de los pozos de entrenamiento que cayeron ahí. Por eso aproxima en **escalera**: la predicción solo puede tomar valores que vio en el entrenamiento.

| | Random Forest | LightGBM |
|---|---|---|
| Idea (M4, Parte 5) | **Bagging** con decorrelación: 500 árboles profundos, cada uno con una muestra bootstrap de los pozos y mirando solo una fracción de las variables en cada corte (`max_features`). Se promedian | **Boosting**: árboles chicos en secuencia; cada uno corrige el error que dejaron los anteriores, con un paso pequeño (`learning_rate` 0,03). No se vio por nombre en clase: es una implementación de boosting de árboles |
| Qué baja | La varianza (promediar árboles distintos) | El sesgo (sumar correcciones), con riesgo de sobreajuste si se agregan demasiados árboles |
| Aleatoriedad | Muestras bootstrap y variables sorteadas | Submuestreo de pozos (80 %) y de variables (80 %) |
| Hiperparámetros probados (diseño §6.3) | `max_features` ∈ {0,33; 0,6} × `min_samples_leaf` ∈ {1; 5; 10} | `num_leaves` ∈ {7; 15; 31} × `n_estimators` ∈ {300; 600}; fijos `min_child_samples` 20, `subsample` 0,8, `colsample_bytree` 0,8 |

**Frente a Ridge**, los dos son más flexibles y menos interpretables (M4, Parte 1): capturan interacciones y relaciones no lineales sin que haya que escribirlas, pero no dan coeficientes legibles y no extrapolan (§5).

**Pipeline.** Es el mismo de la etapa 6 (selección de las 14 entradas por nombre, agrupación «otras» con menos de 10 pozos, imputación por mediana y one-hot), ajustado solo con los pozos de entrenamiento de cada ajuste. La única diferencia es que **no lleva `StandardScaler`**: un árbol solo compara una variable contra un umbral, así que cambiar la escala no cambia los cortes [S]. Se aplica la adenda 01: los 8 pozos con `arranque_irregular` quedan fuera del ajuste, también en los pliegues, y se siguen evaluando.

**Cinco semillas (diseño §6.4, devolución del tutor).** Cada configuración se entrena con las semillas 0 a 4, y todas las decisiones usan el **MAE promedio de las cinco**. Se promedian los MAE, no las predicciones: así se evalúa el modelo tal como se entrena y no un conjunto de cinco modelos.

**Dónde se corrió.** Cada modelo tiene su script (`07_random_forest.py`, `07_lightgbm.py`) y su notebook de Colab; la lectura, el pipeline, los pliegues y el bootstrap están en `07_comun.py`, y `07_comparacion.py` arma la tabla de los cuatro modelos sin entrenar nada. Lucila corrió los dos modelos en Google Colab (decisión de Lucila, pedido del tutor) con **Python 3.13.18, scikit-learn 1.6.1, pandas 2.2.3, numpy 2.4.6 y LightGBM 4.6.0**. Son versiones distintas de las de las etapas 5 y 6, pero el script verifica que la referencia (10.698,30 m³), Ridge (11.272,06 m³) y el bootstrap de la etapa 6 ([−1.501; +2.640]) se reproducen exactamente antes de seguir, y en Colab se reprodujeron [V].

## 3. Elección de hiperparámetros [V]

Cada configuración se entrenó en los dos pliegues internos (2016–2020 → 2021 y 2016–2021 → 2022) con las cinco semillas: 10 MAE por configuración. 2023 no participó.

![Random Forest: MAE de los pliegues por configuración](../resultados/validacion/07_random_forest_hiperparametros.png)

**Lectura.** En Random Forest gana `max_features` 0,33 con `min_samples_leaf` 1 (9.048 m³). Mirar menos variables por corte (0,33) es mejor que mirar más (0,6) con cualquier tamaño de hoja: es la decorrelación de M4, Parte 5, que hace los árboles más distintos entre sí y el promedio más estable. Hojas más chicas también ayudan, porque el promedio de 500 árboles ya controla la varianza. La diferencia entre la mejor y la peor configuración es de 336 m³, y el desvío entre semillas es de 16 a 33 m³: la elección no depende del azar.

![LightGBM: MAE de los pliegues por configuración](../resultados/validacion/07_lightgbm_hiperparametros.png)

**Lectura.** En LightGBM gana la configuración **más chica**: `num_leaves` 7 con 300 árboles (9.697 m³). Pasar a 600 árboles empeora con cualquier tamaño de árbol: con 378 y 549 pozos de ajuste en los pliegues, más correcciones sucesivas aprenden ruido (sobreajuste, M4). Un detalle: con 300 o 600 árboles, `num_leaves` 15 y 31 dan **exactamente el mismo MAE en el pliegue 2021** (9.173,6 con 300 árboles y 9.441,3 con 600). Con `min_child_samples` = 20 y tan pocos pozos de ajuste (378 en el pliegue 2021), los árboles no llegan a tener más de 15 hojas, así que el límite de 31 no se alcanza [S, consistente con los datos]. El desvío entre semillas es mayor que en Random Forest (27 a 116 m³), porque LightGBM depende más del submuestreo.

## 4. Resultados en validación 2023 [V]

### 4.1 Tabla de los cuatro modelos (entregable de la etapa)

| Modelo | Hiperparámetros | MAE (m³) | Desvío entre semillas | Error abs. mediano (m³) | Error rel. mediano | Sesgo medio (m³) | R² |
|---|---|---|---|---|---|---|---|
| Referencia por área | — | 10.698 | — | 8.978 | 24,7 % | −3.025 | −0,033 |
| Ridge (a) | `alpha` 100 | 11.272 | — | 7.885 | 19,7 % | +6.605 | −0,171 |
| Random Forest (a) | `max_features` 0,33, `min_samples_leaf` 1 | **9.994** | 27 | 8.412 | 21,9 % | +4.339 | 0,171 |
| LightGBM (a) | `num_leaves` 7, `n_estimators` 300 | 10.205 | 85 | 7.949 | 20,1 % | +5.132 | 0,113 |

Los árboles son el promedio de las semillas 0 a 4 (232 pozos de validación). Fuente: `07_validacion_cuatro_modelos.csv`.

![MAE de los cuatro modelos y diferencia con la referencia](../resultados/validacion/07_cuatro_modelos.png)

**Lectura.** A la izquierda, los dos árboles tienen el menor MAE, y los cinco puntos de cada barra (una semilla cada uno) están casi superpuestos: la variación por semilla es chica frente a las diferencias entre modelos. A la derecha está la diferencia con la referencia y su intervalo del 95 %. Los tres intervalos cruzan el 0: con 63 PAD de validación, una mejora de 500 a 700 m³ sobre un MAE de 10.700 m³ no alcanza para descartar que sea casualidad. Es la misma situación que con Ridge en la etapa 6, pero del lado opuesto: el punto estimado de los dos árboles queda a la izquierda del 0, y en el bootstrap el árbol mejora a la referencia en la mayoría de las réplicas (81 % para Random Forest y 72 % para LightGBM; `07_comparacion_resumen.json`, no se ve en el gráfico).

### 4.2 Bootstrap por PAD de todos los pares

| Comparación (a − b) | Diferencia de MAE (m³) | IC 95 % | ¿Significativa? |
|---|---|---|---|
| Ridge (a) − referencia | +574 | [−1.501; +2.640] | no |
| Random Forest (a) − referencia | −704 | [−2.235; +832] | no |
| LightGBM (a) − referencia | −493 | [−2.268; +1.262] | no |
| Random Forest (a) − Ridge (a) | −1.278 | [−2.479; −100] | **sí** |
| LightGBM (a) − Ridge (a) | −1.067 | [−2.289; +168] | no |
| LightGBM (a) − Random Forest (a) | +211 | [−273; +716] | no |

2000 réplicas, semilla 2026, los mismos PAD sorteados para todos los modelos y todas las semillas. **Por semilla (informativo, diseño §6.4):** la diferencia con la referencia no es significativa en **ninguna** de las cinco semillas de Random Forest (de −680 a −747 m³) ni de LightGBM (de −404 a −630 m³). La conclusión es estable: no depende de la semilla.

Hay seis comparaciones y no se corrigen por comparaciones múltiples (pendiente ya registrado para el informe). La única significativa, Random Forest frente a Ridge, tiene el extremo del intervalo muy cerca del 0 (−100 m³).

### 4.3 Dónde mejoran los árboles

![MAE por subconjunto](../resultados/validacion/07_mae_por_subconjunto.png)

**Lectura.** En los pozos con rama de hasta 3143 m (196 de 232) los cuatro modelos están muy parejos: la referencia tiene 9.740 m³ y los árboles unos 9.900 m³. **Casi toda la ventaja de los árboles viene de los 36 pozos de rama larga** (> 3143 m, el percentil 95 del entrenamiento): ahí Random Forest tiene 10.446 m³ y LightGBM 11.748 m³, contra 15.916 m³ de la referencia (que no mira la rama y subestima esos pozos en −14.429 m³ en promedio) y 14.850 m³ de Ridge (que los sobrestima en +13.956 m³). Por operadora, los árboles mejoran en YPF (8.319 y 8.459 m³ contra 9.769 de la referencia) pero no en el resto (12.129 y 12.430 contra 11.883): con el 62 % de los pozos, YPF domina lo que aprenden los modelos. Es el sesgo por operadora que se analiza en las etapas 8 y 10.

**Sesgo.** Los tres modelos de aprendizaje sobrestiman 2023 (Ridge en 155 de 232 pozos, Random Forest en unos 152, LightGBM en unos 161), y la referencia subestima. Los árboles sobrestiman menos que Ridge (+4.339 y +5.132 m³ contra +6.605 m³). Una explicación compatible con los datos es el año: Ridge prolonga la tendencia lineal del año a 2023, mientras que un árbol trata 2023 como el último año que vio (2022) [S; se analiza en la etapa 10].

### 4.4 Sobreajuste: entrenamiento frente a validación

![Error en los pozos de ajuste frente a validación 2023](../resultados/validacion/07_entrenamiento_vs_validacion.png)

**Lectura.** Random Forest casi memoriza los pozos de ajuste (MAE 2.719 m³, R² 0,94), algo esperable con hojas de un pozo; LightGBM queda en 5.535 m³ y Ridge en 8.164 m³. En validación los tres terminan entre 10.000 y 11.300 m³. La brecha grande no es por sí sola un problema en Random Forest (sus árboles se ajustan al entrenamiento y el promedio controla la varianza), pero muestra lo que dice M4: el error de entrenamiento no sirve para elegir modelos, y el que importa es el de validación. Además, buena parte del error de validación de los tres modelos es error que ningún modelo puede bajar con estas variables (faltan variables geológicas: error irreducible, M4, Parte 1) o que viene del cambio entre años (*distributional shift*, M2).

### 4.5 Predicho frente a observado

![Random Forest: predicho frente a observado](../resultados/validacion/07_random_forest_predicho_vs_observado.png)

**Lectura de Random Forest.** Los puntos se acercan a la diagonal, pero la nube es más chata: el modelo recorta los extremos hacia el centro. En el promedio de semillas, los 12 pozos con Q12 menor que 15.000 m³ quedan por encima de la diagonal; semilla por semilla, LightGBM lo cumple en 60 de 60 casos y Random Forest en 59 de 60.

![LightGBM: predicho frente a observado](../resultados/validacion/07_lightgbm_predicho_vs_observado.png)

**Lectura de LightGBM.** Los dos árboles siguen la diagonal mejor que la referencia (desaparecen las bandas horizontales de la mediana por área de la etapa 5), pero la nube es más chata que la diagonal: los modelos acercan todo hacia el centro. Ningún modelo anticipa los pozos que rinden mucho menos que pozos parecidos, y eso explica buena parte del sesgo positivo. En los 39 pozos con Q12 mayor que 50.000 m³ pasa lo contrario: Random Forest subestima el 77 % y LightGBM el 67 % (Ridge, el 49 %), aunque su error en ese grupo es menor que el de Ridge (12.114 y 11.442 m³ contra 13.921 m³; semilla 0 en el porcentaje, cinco semillas en el error). Un árbol predice promedios de hojas, así que los extremos quedan recortados. El pozo de unos 120.000 m³ es el más productivo de 2023 y ningún modelo se le acerca.

## 5. Por qué los árboles no extrapolan (condición para avanzar)

![Curva de rama: Ridge frente a los árboles](../resultados/validacion/07_curva_rama.png)

**Qué muestra.** Se toma un pozo típico del entrenamiento (medianas de las variables numéricas, área y operadora más frecuentes, año 2022) y se le alarga la rama de 1000 a 5000 m, manteniendo fijas la arena, el agua y las etapas **por metro** (las cantidades totales crecen con la rama). Cada curva es la predicción de un modelo entrenado con 2016–2022 [V].

**Lectura.**

- **Ridge** es lineal en log: cada metro de rama multiplica la predicción por el mismo factor, y la curva sigue subiendo después de 4477 m, la rama más larga del entrenamiento (102.052 m³ a los 5000 m).
- **LightGBM** sube en escalones y queda **plano en 61.088 m³ desde unos 4250 m**: no hay ningún corte del entrenamiento por encima de ese valor, así que todas las ramas más largas caen en la misma hoja de cada árbol.
- **Random Forest** también se aplana pasada la rama más larga (de 66.700 a 68.900 m³ entre 4500 y 5000 m). Lo poco que sigue subiendo viene de la arena y el agua totales, que crecen con la rama y todavía están dentro de sus propios rangos de entrenamiento [S].

**Por qué pasa (M4, Parte 4).** Un árbol predice con el promedio de los pozos de entrenamiento de cada hoja. Para un pozo con una rama más larga que todas las vistas, el árbol hace las mismas preguntas y termina en la hoja de los pozos de rama más larga: predice lo mismo que para ellos. **No puede inventar un valor mayor que los que vio.** Ridge sí puede, porque su predicción es una fórmula que sigue creciendo.

**Qué implica para ramas más largas.** En validación, **ningún** pozo supera la rama más larga del entrenamiento (la máxima de 2023 es 4343 m), así que validación todavía no pone a prueba la extrapolación pura: por eso los árboles salen bien en los pozos de rama larga. En la prueba, 9 de 619 pozos tienen ramas mayores que 4477 m, y el 36,7 % supera el percentil 95 del entrenamiento (3143 m). Además, cuanto más se aleja un pozo del grueso de los datos, menos pozos hay en esas hojas y menos confiable es su promedio. Por eso importa la P2: en la forma (b) el modelo predice el **Q12 por metro**, que no depende tanto de la rama (Spearman ≈ 0, etapa 4), y la longitud multiplica la predicción **fuera** del modelo. Así, una rama más larga sí da un Q12 mayor, aunque el árbol no extrapole. Se prueba en la etapa 8.

**Lo mismo con el año.** Para un árbol, 2024 y 2025 son iguales a 2022, el último año de entrenamiento (en la validación, lo mismo vale para 2023). Ridge, en cambio, extrapola la tendencia del año. Se analiza en la etapa 10.

La figura de defensa **F13** (`informe/figuras/F13_arboles_no_extrapolan.png`) resume esta sección.

## 6. Condición para avanzar

> *Puedes explicar por qué los modelos de árboles no extrapolan fuera del rango de entrenamiento y qué implica eso para ramas más largas.*

- **Por qué:** un árbol predice con promedios de los pozos de entrenamiento que caen en cada hoja; fuera del rango no hay cortes nuevos, así que la predicción queda plana (§5, F13).
- **Qué implica:** para ramas más largas que las de entrenamiento, los árboles subestiman sistemáticamente si la producción sigue creciendo con la rama. En la prueba hay 9 pozos por encima del máximo de entrenamiento y el 36,7 % por encima del percentil 95. La respuesta del diseño es la forma (b), Q12 por metro (P2, etapa 8).
- **Además,** quedó lo que pide el plan: los dos modelos están en el mismo pipeline, con las versiones registradas, los hiperparámetros elegidos con años internos del entrenamiento y guardados por configuración (`*_hiperparametros*.csv`), las cinco semillas y la tabla de validación de los cuatro modelos con el bootstrap por PAD.

## 7. Verificación cruzada

- **Colab frente al entorno de Claude (Random Forest).** Antes de que Lucila lo corriera en Colab, Claude corrió el mismo script de Random Forest en su entorno (scikit-learn 1.9.1). Eligió los mismos hiperparámetros y dio un MAE de 10.007 m³ (Colab: 9.994 m³), con las mismas conclusiones (−691 m³ frente a la referencia, IC [−2.232; +854]). Las predicciones por pozo difieren en promedio 238 m³, porque el sorteo interno de Random Forest cambia entre versiones de scikit-learn [S]. Valen las cifras de Colab; la corrida de Claude está en `resultados/verificacion/07_rf_entorno_claude/`.
- **Código de LightGBM.** LightGBM no está instalado en el entorno de Claude: el código se probó de punta a punta con un estimador de reemplazo (cifras descartadas) y se corrió de verdad solo en Colab.
- **Avisos en la salida de Colab.** LightGBM repite un aviso de *feature names* (se ajusta con nombres de columnas y se predice sin ellos). Es inofensivo: el orden de las columnas es el mismo en `.fit()` y en `.predict()`.
- **Verificación cruzada con OpenCode/Hy4 Flash, coordinada con Herdr (pedido del tutor, 18/11/2026).** OpenCode (modelo Hy4 Flash, versión gratuita) revisó este documento y los scripts `07_comun.py`, `07_random_forest.py` y `07_lightgbm.py`, y corrió los dos modelos en una copia aislada de `vm/`, sin tocar los entregables (Python 3.14.7, scikit-learn 1.9.1, pandas 3.1.1, numpy 2.5.4, LightGBM 4.6.0). Pasaron las verificaciones internas del script (huella SHA-256 y reproducción exacta de la referencia, Ridge y el bootstrap de la etapa 6). Eligió los mismos hiperparámetros y llegó a las mismas conclusiones [V]:
  - Random Forest: MAE 10.006,9 m³ frente a 9.994,0 m³ en Colab (diferencia 12,9 m³, 0,13 %, por la versión de scikit-learn, como en la corrida del entorno de Claude); frente a la referencia, −691 m³ [−2.232; +854], no significativa; frente a Ridge, sigue siendo significativa.
  - LightGBM: MAE 10.205,2 m³ y bootstrap **idénticos** a los de Colab.
  - Ninguna semilla de ninguno de los dos modelos es significativa frente a la referencia.
  - La revisión del texto encontró cuatro detalles de redacción (81 % y 72 % en lugar de 80 % y 70 %, a qué número de árboles corresponden 9.173,6 y 9.441,3 m³, el 59 de 60 de Random Forest en §4.5 y una «Lectura» por figura en §4.5). Claude confirmó cada hallazgo y Lucila aprobó las correcciones, ya incorporadas. **No cambia ninguna cifra oficial.** Registro en la bitácora del 18/11/2026.

## 8. Relación con la Diplomatura

| Concepto | Dónde aparece |
|---|---|
| Árboles de regresión, aproximación en escalera (M4, Parte 4) | §2 y §5: por qué no extrapolan |
| Bagging, Random Forest y decorrelación (M4, Parte 5) | §3: `max_features` 0,33 gana a 0,6 |
| Boosting (M4, Parte 5) | §2: LightGBM presentado como boosting de árboles |
| Sobreajuste, sesgo-varianza | §3 (600 árboles empeoran) y §4.4 (entrenamiento frente a validación) |
| Hiperparámetros y conjunto de validación (M4, Parte 3) | §3: elegidos en 2021–2022, sin tocar 2023 |
| Error de prueba como variable aleatoria (M4, Parte 3) | §4.2: bootstrap por PAD y cinco semillas |
| Flexibilidad frente a interpretabilidad (M4, Parte 1) | §2: los árboles ganan en flexibilidad y pierden coeficientes legibles |
| *Distributional shift* (M2) | §4.4 y §5: el año y las ramas largas cambian entre particiones |
| Sesgos (M2) | §4.3: los árboles mejoran en YPF pero no en el resto |

## 9. Pendientes para las etapas siguientes

- **Etapa 8:** entrenar las formas (b) de Ridge, Random Forest y LightGBM (Q12 por metro × rama), con las mismas listas de hiperparámetros, las cinco semillas y la adenda 01; aplicar la regla de selección del diseño §9 sobre los ocho candidatos. Con la forma (a), ningún modelo es significativamente mejor que la referencia: si eso se mantiene con la forma (b), la regla elige la referencia (a), que también es un resultado. Si eso pasa, evaluar el plan alternativo con *transformers* tabulares (pendiente ya registrado), o recortarlo si no hay tiempo.
- **Etapa 8:** analizar el error por operadora (YPF frente al resto) con los ocho candidatos.
- **Etapa 10:** el efecto del año en Ridge frente a los árboles (§4.3 y §5); la importancia por permutación del modelo final.
- **Etapa 11:** si el elegido es un árbol, definir cómo predice el prototipo con cinco semillas (diseño, adenda 02, §5).
- **Informe:** declarar que los árboles se corrieron en Google Colab con versiones de bibliotecas distintas de las de las etapas 5 y 6, que se verificó que la referencia, Ridge y el bootstrap se reproducen exactamente, y la verificación cruzada con OpenCode/Hy4 Flash coordinada con Herdr (§7).

## 10. Archivos de la etapa

```text
vm/
  src/07_comun.py                       lectura sin prueba, pipeline, pliegues, bootstrap, gráficos
  src/07_random_forest.py               Random Forest (prefijo random_forest)
  src/07_lightgbm.py                    LightGBM (prefijo lightgbm)
  src/07_comparacion.py                 tabla de los cuatro modelos y bootstrap de todos los pares
  src/figuras_entregables/e07_arboles.py  figuras extra y F13
  notebooks/07_random_forest_colab.ipynb
  notebooks/07_lightgbm_colab.ipynb
  documentacion/07_arboles.md           este documento
  resultados/validacion/
    random_forest.csv, lightgbm.csv     predicción y observado por pozo y semilla (formato del plan)
    *_hiperparametros.csv, *_hiperparametros_detalle.csv   cada configuración, pliegue y semilla
    *_validacion_metricas.csv, *_validacion_por_semilla.csv, *_validacion_subconjuntos.csv
    *_bootstrap.csv, *_bootstrap_por_semilla.csv, *_entrenamiento_vs_validacion.csv
    *_curva_rama.csv, *_resumen.json (con versiones), 07_*_salida_colab.txt
    07_validacion_cuatro_modelos.csv    ENTREGABLE: tabla de validación de los cuatro modelos
    07_bootstrap_pares.csv, 07_validacion_subconjuntos.csv, 07_comparacion_resumen.json
    07_*.png                            gráficos de este documento
  resultados/verificacion/07_rf_entorno_claude/   corrida de verificación de Random Forest
  informe/figuras/F13_arboles_no_extrapolan.png / .svg
colab/etapa7_colab.zip, resultados_etapa7_random_forest.zip, resultados_etapa7_lightgbm.zip
```
