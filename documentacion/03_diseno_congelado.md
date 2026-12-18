---
title: "Etapa 3 · Diseño experimental congelado"
subtitle: "TFI · Producción de petróleo del primer año (Q12) de pozos horizontales nuevos de Vaca Muerta"
---

**Universidad Nacional de Cuyo · Facultad de Ingeniería · Diplomatura de Posgrado en Inteligencia Artificial**

**Estudiante:** Lucila Moreno · **Tutor:** Reynier Leyva La O

**Redactado:** 10/11/2026 · **Congelado:** 10/11/2026, 11:26 (hora de Argentina), con la confirmación de la estudiante · **Versión 2:** 17/11/2026, antes de empezar la etapa 7 y con la prueba 2024–2025 todavía cerrada. La versión 2 incorpora la devolución externa del tutor sobre semillas (antes en la adenda 02, que queda como registro histórico) y corrige tres erratas de forma. La huella SHA-256 de este archivo está en `03_diseno_congelado.sha256` y en `ESTADO_ETAPAS.md`; la huella de la versión 1 (`c90d13b080266f921b6370d7e47f7423642d4ac95d8baf2ce74769200cb93a44`) queda registrada en `ESTADO_ETAPAS.md`.

> **Declaración de uso de IA generativa (consigna §8).** Este documento fue generado con IA generativa (Claude, Anthropic) a partir de la propuesta inicial (etapa 0), las fuentes (etapa 1), la auditoría (etapa 2) y las decisiones que tomó la estudiante el 10/11/2026. La estudiante revisa cada regla y es responsable de su pertinencia.

**Marcas:** [V] verificado con los datos; [S] supuesto o criterio propio; [D] decisión de la estudiante.

## 1. Para qué sirve este documento

Fija **todas** las reglas del experimento antes de entrenar el primer modelo: qué pozos entran, qué se predice, con qué variables, cómo se separan los años, cómo se mide el error, cómo se elige el modelo y cómo se hace la prueba final. Una vez congelado, los resultados no pueden influir en las reglas. Si una regla cambia después, se registra como cambio en `ESTADO_ETAPAS.md`; si cambia después de abrir la prueba (etapa 9), es una desviación del protocolo y se declara en el informe.

**Documentos que rigen.** Este documento, con la adenda 01 del 13/11/2026, es el diseño vigente. La adenda 01 cambia los §3.1 y §6.2 y sigue siendo un documento separado porque nació de los residuos observados en la etapa 6. La devolución del tutor sobre semillas ya está incorporada en los §6.3, §6.4, §9, §10 y §12 de esta versión: el archivo `03_diseno_congelado_adenda_02.md` se conserva solo como registro histórico y ya no rige por separado.

Es la aplicación directa de dos ideas de la Diplomatura:

- **Conjunto de validación y selección de modelos (M4, Parte 3).** Los modelos se comparan y eligen en validación; la prueba se usa una sola vez para estimar el error en datos nuevos. Si la prueba se mirara antes, dejaría de ser una estimación honesta.
- **Ley de Goodhart (M2).** Si la métrica o las reglas se ajustan mirando los resultados, la métrica deja de representar el objetivo real (predecir bien pozos futuros).

## 2. Población

Pozos horizontales de petróleo de la Formación Vaca Muerta (Cuenca Neuquina) que cumplen las reglas de la auditoría (`02_auditoria.md`): R-D1 a R-D12, R-F0 a R-F5 y R-P1 a R-P7. En resumen:

- tipo petrolífero según el primer mes con petróleo (R-D2);
- primera producción entre enero de 2016 y **octubre de 2025** (R-D4, R-D5), para que los 12 meses caigan dentro de los datos (último mes publicado: 2026-09);
- con registro de fractura de Vaca Muerta anterior a la producción (R-F0, R-F4);
- rama de 500 m o más (R-P1, R-P2).

**Total auditado: 1606 pozos [V]** (entrenamiento 755 · validación 232 · prueba 619, de los cuales 2024: 292 y 2025: 327).

**La cohorte 2025 cubre solo enero a octubre [D].** No es una cohorte anual completa: los pozos que empezaron en noviembre o diciembre de 2025 todavía no tienen 12 meses. Se informa así en todas las tablas («2025 (ene.–oct.)»).

**Pozos sin potencia declarada [D].** Los 151 pozos con la potencia marcada como faltante (R-P7, sobre todo Shell y O&G Developments) **se conservan**. Lo único que se descarta es la potencia como variable de entrada (§4).

## 3. Variable objetivo

### 3.1 Q12

**Q12** = petróleo acumulado (m³) en los **12 meses calendario** que empiezan en el primer mes con `prod_pet > 0` (R-D1) [D]:

- un mes con producción 0 cuenta como mes y suma 0 (R-D7). No se excluye ningún pozo por su producción;
- si falta **un** mes sin declarar dentro de la ventana, se imputa con el promedio del mes anterior y el siguiente, y el pozo queda marcado (`mes_faltante_imputable`). Si el mes faltante es el duodécimo y no hay mes siguiente publicado, se usa solo el anterior [S]. Con dos o más meses faltantes el pozo se excluye (R-D6; hoy no hay ninguno [V]);
- un valor negativo dentro de la ventana se toma como 0 (R-D8; hoy no hay ninguno [V]).

### 3.2 Dos formas del objetivo

Cada modelo se entrena con dos formas del objetivo (decisión de la etapa 0):

| Forma | Lo que aprende el modelo | Cómo se vuelve a Q12 |
|---|---|---|
| **(a) directa** | log(Q12) | Q̂12 = exp(predicción) |
| **(b) por metro** | log(Q12 / rama) | Q̂12 = exp(predicción) × rama |

**Por qué el logaritmo.** Q12 es asimétrico (pocos pozos muy productivos) y los efectos del diseño son más bien multiplicativos (el doble de rama no suma una cantidad fija, multiplica). Con el logaritmo, la relación es más cercana a lineal, lo que ayuda a Ridge, y los pozos extremos pesan menos en el ajuste. Al volver con exp(·) la predicción se aproxima a la **mediana** condicional y no a la media; eso es coherente con la métrica principal, porque el MAE es mínimo justamente en la mediana. Por eso no se aplica corrección de retransformación [S].

**Por qué la forma por metro (P2).** Los árboles no extrapolan: para una rama más larga que todas las de entrenamiento predicen como para la más larga que vieron (aproximan en escalera, M4, Parte 4). En la forma (b), la longitud multiplica la predicción fuera del modelo, de modo que una rama más larga sí produce un Q12 mayor. La prueba tiene un 36,7 % de pozos con rama mayor que el percentil 95 del entrenamiento [V].

## 4. Variables de entrada

### 4.1 Permitidas

Solo información conocida **al terminar el pozo**, antes del primer mes de producción.

| Variable | Origen | Tipo | Tratamiento |
|---|---|---|---|
| Longitud y latitud de la boca del pozo | `coordenadax`, `coordenaday` | numérica | tal cual (grados) |
| Área de concesión | `areapermisoconcesion` (primer mes con petróleo, R-D3) | categórica | agrupación (§4.3) y one-hot |
| Operadora | `empresa` unificada (R-D3) | categórica | agrupación (§4.3) y one-hot |
| Tipo de terminación | `tipo_terminacion` | categórica | agrupación (§4.3) y one-hot |
| Rama (m) | `longitud_rama_horizontal_m` | numérica | completa por construcción |
| Etapas | `cantidad_fracturas` | numérica | faltante si R-P3 |
| Arena total (t) | nacional + importada | numérica | faltante si R-P4 |
| Agua (m³) | `agua_inyectada_m3` | numérica | faltante si R-P5 |
| Presión máxima (psi) | `presion_maxima_psi` | numérica | faltante si R-P6 |
| Etapas por 1000 m | etapas / rama × 1000 | numérica | faltante si etapas es faltante |
| Arena por metro (t/m) | arena / rama | numérica | faltante si arena es faltante |
| Agua por metro (m³/m) | agua / rama | numérica | faltante si agua es faltante |
| Año | año del primer mes con petróleo | numérica | tal cual [D] |

Las intensidades se calculan con los valores originales: si un valor está marcado como faltante, su intensidad también lo está, y el pipeline las imputa por separado.

**Sobre el año.** Representa la deriva tecnológica y operativa que las otras variables no capturan. Se comporta distinto según el modelo, y eso se analiza en la etapa 10: Ridge extrapola la tendencia lineal a 2024–2025; los árboles tratan 2024 y 2025 como el último año visto en entrenamiento.

### 4.2 Excluidas

**Potencia de los equipos (hp) [D].** Se excluye como variable de entrada. Motivos: falta en el 9 % de los pozos, el faltante coincide casi por completo con dos operadoras (Shell declara 2000 hp en todas sus fracturas, un valor de relleno [S]) y un indicador de faltante solo repetiría la información de la operadora. Imputarla equivaldría a inventarle un valor a toda una operadora. Es una decisión por calidad de datos (M2: la mala calidad como fuente de sesgo). Los pozos se conservan (§2).

**Prohibidas por fuga de información.** Cualquier dato conocido recién al producir o después:

- producción de petróleo, gas o agua de cualquier mes (`prod_pet`, `prod_gas`, `prod_agua`), salvo para calcular Q12;
- tiempo efectivo (`tef`), sistema de extracción (`tipoextraccion`), estado del pozo (`tipoestado`);
- fechas de carga y rectificaciones (`fechaingreso`, `rectificado`, `fecha_data`);
- registros de fractura posteriores a la producción (refracturas, R-F4);
- las banderas de la auditoría (`mes_faltante_imputable`, `arranque_irregular`, marcas de faltante): se usan solo para analizar errores.

**No usadas por falta de documentación o redundancia.** `profundidad`, `vida_util`, columnas de inyección, `areayacimiento` (el área de concesión cumple ese papel), `idempresa`, `sigla`, provincia.

**Pozos vecinos.** No se usan variables construidas con otros pozos. Si en algún momento se agregaran, solo podrían usar pozos que completaron sus 12 meses antes del primer mes del pozo que se predice.

### 4.3 Categorías poco frecuentes: «otras» [D]

**Qué es y qué no es.** Esta regla **no elimina ni junta pozos**: cada pozo sigue siendo una fila con sus propios datos y su propio Q12. Lo único que cambia es la **etiqueta** de una variable categórica antes de codificarla.

**El problema.** Para que un modelo use una variable como la operadora, se la convierte con *one-hot* (M4, Parte 1): una columna de 0 y 1 por cada operadora. Si una operadora tiene, por ejemplo, 3 pozos en el entrenamiento:

- el modelo estima su efecto con solo esos 3 pozos, lo que en la práctica es aprender el ruido de esos pozos (sobreajuste, M4);
- si en validación o prueba aparece una operadora que no estaba en el entrenamiento, no tiene columna propia.

**La regla.** En **área, operadora y tipo de terminación**, toda categoría con **menos de 10 pozos en el entrenamiento** del ajuste correspondiente pasa a llamarse «otras», y todas esas categorías comparten una sola columna. Una categoría que aparece en validación o prueba y no está en el entrenamiento también pasa a «otras».

**Ejemplo.** Un pozo de una operadora con 3 pozos de entrenamiento queda en la tabla con su rama, su arena, sus coordenadas y su Q12; solo su operadora pasa de «Operadora X» a «otras». En tipo de terminación, «camisas deslizables» tiene 12 pozos en toda la población [V], así que probablemente quede en «otras».

**Con qué se cuenta.** El conteo de los 10 pozos se hace siempre con el entrenamiento de cada ajuste (pliegues internos del §6.3, 2016–2022 o 2016–2023), nunca con validación ni prueba. La ubicación de los pozos agrupados sigue representada por sus coordenadas.

## 5. Partición temporal

| Conjunto | Año de primera producción | Pozos [V] | Uso |
|---|---|---:|---|
| Entrenamiento | 2016–2022 | 755 | Ajustar modelos e hiperparámetros |
| Validación | 2023 | 232 | Comparar candidatos y elegir el final |
| Prueba | 2024–2025 (ene.–oct.) | 619 | Evaluación final, **una sola vez** (etapa 9) |

**«Año» = año calendario del primer mes con petróleo (R-D1) [D].**

### 5.1 Por qué no una partición aleatoria

En clase se usaron `train_test_split` aleatorio y k-fold (M4, Partes 2 y 3). Esos métodos suponen que los datos de prueba vienen de la misma distribución que los de entrenamiento. Acá no es así:

1. **El uso real es predecir pozos que todavía no existen.** Quien planifica en 2026 solo tiene pozos anteriores. La evaluación tiene que reproducir esa situación.
2. **El diseño de los pozos cambia año a año (*distributional shift*, M2).** La rama mediana pasa de 1411 m en 2016 a 3051 m en 2025 y la arena de 4260 a 11.761 t [V]. Una partición aleatoria pone pozos de 2025 en el entrenamiento: el modelo «ya vio» los diseños nuevos y el error medido no refleja la dificultad de extrapolar.
3. **Pozos contemporáneos y vecinos están correlacionados.** Pozos del mismo PAD y de la misma campaña comparten geología, operadora y diseño. Si uno queda en entrenamiento y su vecino en prueba, el modelo casi «copia» la respuesta.

Las tres cosas hacen que la partición aleatoria dé un error **demasiado optimista**. La tesis de Fernández Gazzaniga (2026) lo muestra para pozos de gas: R² 0,754 con partición estratificada y 0,254 con prueba desde 2023 (pp. 3 y 64). En la etapa 10 se repite la comparación con los datos de este trabajo (solo 2016–2023).

### 5.2 Simplificación declarada: el retraso de 12 meses

Para conocer el Q12 de un pozo hay que esperar 12 meses. En sentido estricto, al planificar un pozo de comienzos de 2023 todavía no se conoce el Q12 de los pozos de fines de 2022. El diseño entrena con la cohorte completa del año anterior (2016–2022 para validar en 2023; 2016–2023 para probar en 2024–2025), como si esos Q12 ya estuvieran disponibles. Se acepta como simplificación [S], se declara como limitación y es lo que mide la pregunta opcional P3 (reentrenamiento anual).

## 6. Modelos candidatos

Ocho candidatos: cuatro modelos × dos formas del objetivo (§3.2).

| Modelo | Qué es (Diplomatura) | Preprocesamiento |
|---|---|---|
| **Referencia por área** | Curva tipo simple, sin aprendizaje automático: mediana por área del entrenamiento. Mide el valor de la información del modelo frente a una decisión sin modelo (M4) | ninguno |
| **Ridge** | Regresión lineal con regularización L2 (M4): paramétrica e interpretable; puede extrapolar | imputación + `StandardScaler` + one-hot |
| **Random Forest** | Bagging de árboles con decorrelación (M4, Parte 5): flexible, no extrapola | imputación + one-hot |
| **LightGBM** | Implementación de *boosting* de árboles (M4, Parte 5): cada árbol corrige los errores de los anteriores; no se vio por nombre en clase | imputación + one-hot |

### 6.1 Referencia por área

- Forma (a): Q̂12 = mediana de Q12 de los pozos de entrenamiento del área.
- Forma (b): Q̂12 = mediana de Q12/rama de los pozos de entrenamiento del área × rama del pozo.

**Cómo predice.** La referencia predice cada pozo por separado, pero el valor que le asigna sale de **otros pozos**: los de entrenamiento de su misma área. Por ejemplo, a un pozo de 2023 en Loma Campana le asigna la mediana del Q12 de los pozos de entrenamiento (2016–2022) de Loma Campana.

**Respaldo para áreas con pocos pozos [D].** Si el pozo está en un área con muy pocos pozos de entrenamiento, esa mediana no sirve:

- con 0 pozos, no existe y el pozo quedaría sin predicción;
- con 1 o 2 pozos, la «mediana» es el valor de uno o dos pozos, y si alguno fue excepcional la predicción queda muy desviada.

**Regla:** si el área del pozo tiene **menos de 5 pozos de entrenamiento** (o ninguno), se le asigna la mediana de **todo** el entrenamiento, en la forma (a) o (b) según corresponda. El pozo sigue siendo individual; solo cambia de qué pozos sale su predicción. Esta regla estaba pendiente para la etapa 5; se adelanta acá para fijarla antes de ver errores de validación. El mismo umbral se usa al recalcular la referencia con 2016–2023 para la prueba.

### 6.2 Pipeline común

Con `scikit-learn` (`Pipeline` + `ColumnTransformer`), ajustado **solo con el entrenamiento** de cada ajuste:

1. agrupación de categorías poco frecuentes (§4.3);
2. imputación de numéricas con la **mediana** del entrenamiento;
3. estandarización (`StandardScaler`) solo para Ridge. Después de las reglas de plausibilidad no quedan valores extremos imposibles, así que no hace falta `RobustScaler` [S];
4. one-hot de área, operadora y tipo de terminación, con las categorías desconocidas enviadas a «otras»;
5. modelo.

Ninguna transformación se ajusta con datos de validación o prueba (condición para avanzar de la etapa 6).

### 6.3 Hiperparámetros

**Qué son.** Los hiperparámetros son ajustes que se fijan **antes** de entrenar y que el modelo no aprende solo de los datos (M4): cuánta regularización usa Ridge (`alpha`), cuántos pozos como mínimo tiene cada hoja de un árbol, cuántos árboles tiene LightGBM. Hay que elegir un valor para cada uno, y la pregunta es con qué datos.

**Por qué no se eligen con 2023.** Validación 2023 sirve para **comparar** los cuatro modelos y elegir el final. Si además se usara para elegir los hiperparámetros, cada modelo quedaría ajustado a medida de 2023 y su MAE en ese año saldría optimista. Es la regla de M4, Parte 3: los datos que se usan para elegir dejan de servir para medir.

**De dónde salen, entonces.** De los años del propio entrenamiento. **El entrenamiento sigue siendo 2016–2022**; la elección de hiperparámetros ocurre *adentro* de esos años, simulando a escala lo mismo que se hará después: entrenar con años anteriores y evaluar en el año siguiente. Es la idea del k-fold de clase, pero respetando el orden del tiempo.

**Orden completo para cada modelo:**

1. Para cada valor de la lista, entrenar con 2016–2020 y medir el MAE en 2021 (pliegue A); entrenar con 2016–2021 y medir el MAE en 2022 (pliegue B). En Random Forest y LightGBM, cada pliegue se repite con las semillas 0 a 4 (§6.4).
2. Quedarse con el valor de menor MAE promedio de los **diez resultados** (dos pliegues × cinco semillas en los modelos con aleatoriedad; dos resultados en Ridge).
3. Con ese valor, entrenar con **todo 2016–2022**.
4. Evaluar en **2023** y comparar con los otros modelos (§9).

Las listas son cortas y quedan escritas ahora. Los dos pliegues son de ventana creciente:

| Pliegue | Entrena con | Evalúa en |
|---|---|---|
| A | 2016–2020 | 2021 |
| B | 2016–2021 | 2022 |

Se elige la configuración con menor **MAE promedio (m³) de los dos pliegues y de las cinco semillas** (diez valores en los modelos con aleatoriedad). Después se reentrena con 2016–2022 y se evalúa en validación 2023. 2023 no participa en la elección de hiperparámetros.

| Modelo | Configuraciones | Fijos |
|---|---|---|
| Ridge | `alpha` ∈ {0,1; 1; 10; 100; 1000} (5) | — |
| Random Forest | `max_features` ∈ {0,33; 0,6} × `min_samples_leaf` ∈ {1; 5; 10} (6) | `n_estimators` = 500 |
| LightGBM | `num_leaves` ∈ {7; 15; 31} × `n_estimators` ∈ {300; 600} (6) | `learning_rate` = 0,03; `min_child_samples` = 20; `subsample` = 0,8 con `subsample_freq` = 1; `colsample_bytree` = 0,8 |

La misma lista se usa para las dos formas del objetivo. Cada configuración y su resultado se guardan en `vm/resultados/validacion/`.

### 6.4 Semillas

Toda la aleatoriedad usa semillas fijas (`numpy.random.default_rng`, `random_state`). Random Forest y LightGBM se entrenan con las semillas **0, 1, 2, 3 y 4** en cada configuración, en los pliegues internos, en la validación 2023 y en la prueba. Todas las decisiones usan el **MAE promedio de las cinco semillas**: elección de hiperparámetros (§6.3), ganador en validación (§9) y diferencia en la prueba (§10). Se informa además el MAE de cada semilla, su media y su desvío. Se promedian los **MAE de las cinco semillas, no las predicciones**: así se evalúa cada modelo tal como se entrena, y no un conjunto combinado. La petición del tutor era que la conclusión no dependa de una sola semilla. Ridge y la referencia por área no tienen pasos aleatorios y dan el mismo resultado con cualquier semilla.

## 7. Métricas

Todas en m³, sobre Q12 retransformado (§3.2). Con *y* el observado y *ŷ* el predicho:

| Métrica | Definición | Papel |
|---|---|---|
| **MAE** | media de \|ŷ − y\| | **principal**: selección y comparación |
| Error absoluto mediano | mediana de \|ŷ − y\| | robustez |
| Error relativo mediano | mediana de \|ŷ − y\| / y | lectura en % |
| Sesgo medio | media de (ŷ − y) | ¿sobrestima o subestima? En total y por año |
| R² | 1 − SSE / SST | secundaria, solo para comparar con antecedentes |

**Por qué MAE y no MSE/RMSE (diferencia con lo visto en clase, M4).** El MSE eleva los errores al cuadrado, así que unos pocos pozos excepcionales dominarían la comparación. El MAE es más robusto a esos pozos y se lee directamente en m³ por pozo, la unidad con la que trabaja quien planifica. Elegir una métrica que represente el objetivo real es la lección de la ley de Goodhart (M2).

**Subconjuntos fijos para informar** (no cambian la selección):

- por año (2024 y 2025 por separado en la prueba);
- **rama larga:** rama mayor que **3143 m**, el percentil 95 de la rama en el entrenamiento 2016–2022 [V]. El umbral queda fijo también para la prueba (P2);
- por operadora: YPF frente al resto;
- con y sin las banderas `mes_faltante_imputable` y `arranque_irregular`.

En los modelos con semillas, las métricas de esta sección y P2 (§10) se informan con el **promedio de las cinco semillas y su desvío**.

## 8. Intervalos de confianza: bootstrap por PAD

### 8.1 Qué es el PAD y por qué importa

Un **PAD** es la locación en superficie desde la que se perforan varios pozos horizontales, uno al lado del otro. Esos pozos comparten geología, operadora, diseño y campaña, así que sus errores de predicción se parecen: si el modelo subestima uno, probablemente subestima los demás.

El error de prueba es una **variable aleatoria** (M4, Parte 3): con otros pozos habría salido otro valor. El bootstrap estima cuánto podría variar. Si se remuestrearan pozos sueltos, se trataría a seis pozos de un mismo PAD como seis evidencias independientes, cuando valen bastante menos. El intervalo saldría demasiado angosto y una diferencia casual podría parecer significativa. Remuestreando **PAD enteros** se respeta esa dependencia.

### 8.2 PAD aproximado [D]

Los datos no traen el PAD. Se aproxima con las coordenadas de la boca del pozo, que son constantes por pozo y se conocen antes de producir (no hay fuga):

- distancias entre pozos en metros (fórmula del haversine sobre latitud y longitud);
- dos pozos están en el mismo PAD si están a **menos de 50 m**, y la relación se encadena (si A está cerca de B y B de C, los tres van juntos: agrupamiento por enlace simple);
- se calcula una vez sobre los 1606 pozos. Un mismo PAD puede tener pozos de varios años; en cada evaluación se remuestrean solo los pozos del conjunto evaluado.

Con este criterio, en la etapa 1 salieron 827 grupos de 1 a 6 pozos sobre 2667 pozos horizontales de Vaca Muerta [V]. El conteo para la población de 1606 pozos y por partición se calcula en la etapa 4.

**Por qué 50 m y no 25 m.** Un umbral chico corta PAD reales en pedazos y vuelve a subestimar la incertidumbre. Uno grande puede juntar dos PAD distintos, y eso solo ensancha un poco el intervalo. Entre los dos errores se prefiere el que hace más prudente la conclusión.

### 8.3 Procedimiento

1. Sobre los pozos evaluados (validación o prueba), se sortean PAD con reposición hasta igualar la cantidad de PAD del conjunto.
2. En la muestra se calcula **MAE(modelo A) − MAE(modelo B)** con los mismos pozos para los dos (comparación pareada).
3. Se repite **2000 veces** con semilla fija (`default_rng(2026)`).
4. El intervalo de confianza del 95 % es el percentil 2,5 a 97,5 de las 2000 diferencias.
5. La diferencia es **significativa** si el intervalo no contiene el 0.

Se usa en la regla de selección (§9) y en la prueba final (diferencia del modelo elegido frente a la referencia).

## 9. Regla de selección

Se aplica en la etapa 8 con los resultados de validación 2023, sin excepciones:

1. **Ganador por MAE:** el candidato (de los ocho) con menor MAE promedio de las cinco semillas en validación 2023.
2. **Orden de simplicidad:** referencia (a) < referencia (b) < Ridge (a) < Ridge (b) < Random Forest (a) < Random Forest (b) < LightGBM (a) < LightGBM (b). Dentro de cada modelo se considera más simple la forma directa.
3. **Preferencia por lo simple:** se recorren los candidatos más simples que el ganador, del más simple al más complejo. Se elige el primero cuya diferencia de **MAE promedio** con el ganador **no sea significativa** según el bootstrap por PAD (§8.3). Si ninguno cumple, queda el ganador.
4. Si el elegido es la referencia, ese es el resultado y se informa como tal.

**Bootstrap con cinco semillas.** En cada una de las 2000 réplicas se sortean los mismos PAD (semilla `default_rng(2026)`). Con esos pozos se calcula el MAE de cada semilla del modelo A, se promedian los cinco y se resta el MAE promedio del modelo B, promediado de la misma forma si también tiene semillas. El intervalo del 95 % y la regla de significancia no cambian. Se informa además en cuántas de las cinco semillas la diferencia con la referencia es significativa; si un modelo le gana en unas y no en otras, la ventaja no es estable y se dice así.

Las comparaciones múltiples no se corrigen [S]: la regla se usa para elegir, no para afirmar efectos. Se declara en el informe.

## 10. Prueba final (etapa 9)

1. Los ocho candidatos, con los hiperparámetros elegidos en los pliegues internos (§6.3), se reentrenan con **2016–2023**; los modelos con aleatoriedad se reentrenan con las cinco semillas (§6.4). El pipeline (agrupación, imputación, escalas) se reajusta con esos años. La referencia por área se recalcula con 2016–2023.
2. Se predicen los pozos 2024–2025 **una sola vez** y se calculan las métricas del §7, en total y por año.
3. **Resultado principal (P1):** MAE promedio de las cinco semillas del modelo elegido frente a la referencia por área (a), con el intervalo bootstrap por PAD de la diferencia.
4. **P2 en prueba:** errores de las formas (a) y (b) en los pozos con rama mayor que 3143 m, con promedio y desvío de las cinco semillas.
5. Los otros candidatos se informan como información descriptiva. **No cambian la elección**.
6. Si aparece un error de código, se corrige, se vuelve a ejecutar y se registra la corrección en `ESTADO_ETAPAS.md` y en el informe.

**Hasta la etapa 9 no se calcula ni se mira ningún resumen de producción de 2024–2025**: ni Q12, ni medianas, ni gráficos. La etapa 4 construye la tabla completa, pero la exploración (tarea 6) usa solo 2016–2023.

## 11. Pregunta opcional P3 (si hay tiempo)

Reentrenamiento anual: para predecir la cohorte 2025 se reentrena con 2016–2024 y se compara con el modelo entrenado con 2016–2023. Se hace después de la prueba principal y no modifica sus resultados. Se elimina primero si falta tiempo.

## 12. Resumen de decisiones de esta etapa

| Punto | Decisión | Origen |
|---|---|---|
| Potencia | Fuera como variable; los 151 pozos se conservan. La propuesta inicial no se modifica: la diferencia se explica en el §13 | [D] 10/11/2026 |
| Año | Año del primer mes con petróleo; también es variable de entrada | [D] |
| Categorías poco frecuentes | < 10 pozos de entrenamiento → etiqueta «otras» (área, operadora, terminación); no se eliminan pozos | [D] 10/11/2026 |
| Q12 | Meses calendario, ceros cuentan, imputación R-D6 de un mes faltante | [D] |
| Cohorte 2025 | Enero a octubre | [D] |
| PAD | Enlace simple a < 50 m sobre coordenadas de boca de pozo | [D] |
| Objetivo | log(Q12) y log(Q12/rama), retransformado con exp | etapa 0 + [S] |
| Respaldo de la referencia | < 5 pozos de entrenamiento en el área → mediana de todo el entrenamiento | [D] 10/11/2026, adelantado de la etapa 5 |
| Hiperparámetros | Listas del §6.3, elegidas dentro de 2016–2022 con pliegues que evalúan en 2021 y 2022; 2023 no participa | [D] 10/11/2026 |
| Semillas | RF y LightGBM: cinco semillas (0 a 4) en pliegues, validación y prueba; todas las decisiones usan el MAE promedio. Se promedian MAE, no predicciones. Ridge y referencia no tienen pasos aleatorios | [D] 17/11/2026, devolución del tutor |
| Umbral de rama larga | 3143 m, fijo para validación y prueba | [V] |
| Bootstrap | 2000 réplicas, pareado, IC 95 % percentil, semilla 2026 | [S] |
| Retraso de 12 meses | Simplificación declarada | [D] 10/11/2026 |

## 13. Relación con la propuesta inicial (etapa 0)

La propuesta inicial (`00_propuesta_inicial.md`, etapa 0) **no se modifica** [D]. Es el documento de partida y muestra el diseño tal como se pensó antes de conocer los datos en detalle. A partir de este documento, **manda el diseño congelado**: donde los dos difieren, vale lo escrito acá.

**Cambio respecto de la propuesta: la potencia.**

| | Propuesta inicial (§7.3) | Diseño congelado (§4.2) |
|---|---|---|
| Potencia de los equipos de fractura | Variable permitida | **Excluida como variable de entrada.** Los 151 pozos sin ese dato se conservan |

- **Qué se encontró:** la auditoría (etapa 2, R-P7) detectó que la potencia falta o es inválida en el 9 % de la población, casi toda de dos operadoras. Shell declara 2000 hp en todas sus fracturas, cuando la mediana del resto es de 40.000 hp.
- **Por qué se excluye:** el faltante coincide con la operadora. Imputarlo sería inventarle un valor a toda una operadora, y un indicador de faltante repetiría la información de la variable operadora. Es una decisión por calidad de datos (M2).
- **Qué no cambia:** la población (los pozos siguen en la tabla) ni el resto de las variables de diseño.
- **Cómo se informa:** en la metodología del informe, como una modificación de la propuesta justificada por la auditoría.

**Precisiones que no contradicen la propuesta.** Completan detalles que la propuesta dejaba abiertos:

- conteos definitivos de la auditoría (1606 pozos: 755 / 232 / 619) en lugar de los preliminares (1550: 734 / 217 / 599);
- cohorte 2025 limitada a enero–octubre;
- PAD aproximado por coordenadas a menos de 50 m (la propuesta lo nombraba sin definirlo);
- categorías poco frecuentes agrupadas en «otras» (§4.3) y respaldo de la referencia (§6.1);
- listas de hiperparámetros y pliegues internos en 2021 y 2022 (la propuesta los anticipaba como ejemplo);
- orden de simplicidad de la regla de selección (§9) y simplificación del retraso de 12 meses (§5.2).

## 14. Pendientes para las etapas siguientes

- **Etapa 4:** contar los PAD aproximados por partición; aplicar la imputación R-D6 al calcular Q12; reconciliar los 1606 pozos con los 1550 preliminares; exploración solo con 2016–2023.
- **Etapa 6:** confirmar que el pipeline reproduce el §6.2.
- **Etapa 7:** verificar que LightGBM está instalado en la computadora de trabajo y registrar las versiones de las bibliotecas.
- **Etapa 10:** comparar con una partición aleatoria de 2016–2023 (§5.1) y analizar el efecto del año en Ridge frente a los árboles (§4.1).
