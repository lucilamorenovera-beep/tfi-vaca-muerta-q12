---
title: "Etapa 3 · Adenda 03 al diseño congelado"
subtitle: "TFI · Producción de petróleo del primer año (Q12) de pozos horizontales nuevos de Vaca Muerta"
---

**Universidad Nacional de Cuyo · Facultad de Ingeniería · Diplomatura de Posgrado en Inteligencia Artificial**

**Estudiante:** Lucila Moreno · **Tutor:** Reynier Leyva La O

**Fecha:** 19/11/2026, durante la etapa 8 · **Aprobada por la estudiante:** 19/11/2026 · **Antes de abrir la prueba:** sí (la prueba 2024–2025 sigue cerrada) · **Antes de correr los *transformers*:** sí · **Después de ver la validación 2023 de los ocho candidatos originales:** sí (ver §5).

> **Declaración de uso de IA generativa (consigna §8).** Esta adenda fue generada con IA generativa (Claude, Anthropic) a partir de una devolución del tutor (tutoría del 17/11/2026) y de la decisión de la estudiante del 19/11/2026. La información sobre los modelos y sus licencias se tomó de sus páginas oficiales el 19/11/2026. La decisión de aplicarla la tomó la estudiante, que es responsable de su pertinencia.

**Marcas:** [V] verificado con los datos o con la fuente citada; [S] supuesto o criterio propio; [D] decisión de la estudiante.

## 1. Qué es esta adenda

El diseño congelado, versión 2 (`03_diseno_congelado.md`, huella `171ad7d5…`, que ya incorpora la adenda 02), y la adenda 01 (`03_diseno_congelado_adenda_01.md`, huella `4bfb4ffd…`) **no se editan**: sus huellas tienen que seguir coincidiendo. Este documento agrega candidatos a los §6, §6.2, §6.3, §9 y §10 del diseño. Donde los documentos difieren, vale esta adenda. La adenda 01 y las cinco semillas del diseño versión 2 siguen vigentes. El cambio está registrado en `ESTADO_ETAPAS.md`, en el registro de cambios en etapas terminadas.

## 2. El cambio: cuatro candidatos nuevos

Se suman dos modelos de la familia de los **modelos fundacionales para tablas** (*tabular foundation models*), cada uno con las dos formas del objetivo del §3.2. Los candidatos pasan de **ocho a doce**.

| Modelo | Qué es | Versión de los pesos | Licencia [V] |
|---|---|---|---|
| **TabPFN v2** (Prior Labs; Hollmann et al., *Nature*, 2025) | *Transformer* preentrenado con millones de tablas sintéticas. No ajusta pesos con nuestros datos: recibe los pozos de entrenamiento como **contexto** y predice los nuevos en una sola pasada (*in-context learning*) | v2 (`ModelVersion.V2`), elegida explícitamente | Prior Labs License: Apache 2.0 con un requisito adicional de atribución |
| **TabICLv2** (Qu et al., INRIA, 2026) | Misma idea, con otra arquitectura y otro preentrenamiento. Código y pesos abiertos | checkpoint de regresión por defecto del paquete `tabicl` | BSD 3-Clause |

**Orden de simplicidad ampliado (§9, paso 2):**

referencia (a) < referencia (b) < Ridge (a) < Ridge (b) < Random Forest (a) < Random Forest (b) < LightGBM (a) < LightGBM (b) < **TabPFN (a) < TabPFN (b) < TabICL (a) < TabICL (b)**.

Los *transformers* van al final porque son los menos interpretables y los que más dependen de un preentrenamiento externo [S]. Entre los dos, TabPFN va primero porque es el más establecido (publicado y usado desde 2025) [S]. Dentro de cada modelo, la forma directa (a) es más simple que la (b), como en el diseño.

**La regla de selección no cambia:** ganador = menor MAE promedio de las cinco semillas en validación 2023, entre los **doce** candidatos. Después se recorren los más simples que el ganador y se elige el primero cuya diferencia con el ganador no sea significativa según el bootstrap por PAD.

## 3. Cómo se entrenan

| Aspecto | TabPFN v2 y TabICLv2 | Por qué |
|---|---|---|
| Entradas | Las mismas 14 del §4.1 (11 numéricas y 3 categóricas), seleccionadas por nombre | Comparación justa con los otros candidatos |
| Objetivo | Forma (a): log(Q12). Forma (b): log(Q12/rama), y después × rama. Retransformación con exp, sin corrección | §3.2 sin cambios |
| Ajuste | Sin los pozos con `arranque_irregular` (adenda 01): quedan fuera del **contexto** que recibe el modelo. Se evalúan todos | Adenda 01 |
| Categorías | Agrupación «otras» del §4.3 (< 10 pozos), ajustada con el entrenamiento. **Sin one-hot:** las categorías entran como categóricas (TabPFN: codificación ordinal y `categorical_features_indices`; TabICL: columnas de texto, que el modelo codifica solo) | Las dos documentaciones desaconsejan el one-hot [V]. Cambia la codificación respecto del §6.2, no la información |
| Numéricas | **Sin imputar y sin escalar:** los dos modelos tratan los faltantes y normalizan internamente | Las documentaciones recomiendan no escalar [V]. Todo lo que hacen internamente lo aprenden solo del contexto de entrenamiento |
| Hiperparámetros | **Ninguno se elige:** se usan los valores por defecto de cada paquete. No hay lista que recorrer | Son modelos sin ajuste por diseño; elegir hiperparámetros agregaría más búsquedas después de ver la validación |
| Pliegues 2021 y 2022 | Se calculan y se informan (MAE por pliegue y por semilla), pero **no deciden nada** | Mantener la misma información que los otros modelos |
| Semillas | `random_state` = 0, 1, 2, 3 y 4; decisiones con el MAE promedio de las cinco | Diseño versión 2, §6.4 |
| Predicción de TabPFN | `output_type="median"` sobre el logaritmo | Coherente con el §3.2: la mediana del log retransformada es la mediana de Q12, que es lo que minimiza el MAE |
| Predicción de TabICL | la predicción por defecto del paquete | El paquete no documenta una opción de mediana [S] |
| Dónde se corren | Google Colab, con GPU si está disponible (si no, CPU). Se registran la versión de cada paquete, del checkpoint y el dispositivo | En el entorno de Claude no se pueden instalar paquetes |
| Bootstrap | El mismo del §8.3 y del §9 (2000 réplicas, `default_rng(2026)`, 63 PAD de validación) | Sin cambios |

**Si un modelo no se puede correr** (por ejemplo, si los pesos de TabPFN v2 exigieran un registro o un token, o si el paquete no instala en Colab), ese modelo **se excluye** y se declara. No se reemplaza por otra versión ni por otro modelo, porque eso sería volver a elegir después de ver resultados [S].

**Determinismo.** En GPU, dos corridas con la misma semilla pueden diferir en los últimos decimales por el orden de las sumas en punto flotante. La propia documentación de TabPFN lo advierte [V]. Valen las cifras de la corrida registrada en Colab.

## 4. Por qué estos dos y no otros

1. **Lo pidió el tutor** (tutoría del 17/11/2026), como plan alternativo si ningún modelo le ganaba a la referencia. La condición se cumplió en la etapa 8 [V] y la estudiante decidió sumarlos a la selección [D].
2. **Están pensados para tablas chicas.** TabPFN v2 y TabICLv2 fueron preentrenados con millones de tablas sintéticas y están entre los mejores modelos de los benchmarks públicos de datos tabulares de tamaño chico y mediano (TabArena, TALENT) [V, según sus autores]. Nuestro problema tiene 747 pozos de ajuste y 14 variables.
3. **No necesitan búsqueda de hiperparámetros.** Esto importa acá porque se suman después de ver la validación: cada configuración extra sería otra oportunidad de ganar por azar.
4. **Licencias que permiten uso académico y reproducible sin registro** [V]. Las versiones más nuevas de TabPFN (2.5, 2.6 y 3) usan licencias no comerciales y piden una cuenta y un token de Prior Labs. Por eso se fijan los pesos v2, que tienen licencia Apache 2.0 con atribución.

**Por qué no FT-Transformer ni SAINT.** Son *transformers* que se entrenan desde cero con nuestros datos. Necesitan muchas más filas y una búsqueda de hiperparámetros (capas, dimensión, tasa de aprendizaje, épocas). Los benchmarks comparativos muestran que, en tablas chicas y medianas, no superan al boosting de árboles [V, Grinsztajn et al., 2022; Shmuel et al., 2024]. Con 747 pozos tendrían alta varianza (M4: sesgo-varianza) y agregarían justo la búsqueda que el punto 3 quiere evitar.

**Relación con el módulo 5 (deep learning).** La propuesta y el diseño descartaban el deep learning porque el propio resumen del M5 dice que conviene con conjuntos masivos o con datos no tabulares. Los modelos fundacionales no contradicen esa idea, la rodean: la «gran cantidad de datos» está en el preentrenamiento sintético, no en nuestros pozos. El modelo no aprende pesos con los 747 pozos; los usa como ejemplos de contexto. Esto se explica en el informe al justificar el uso de deep learning.

## 5. Declaración de transparencia

Esta adenda se escribió **después de ver la validación 2023 de los ocho candidatos originales** (etapa 8, 19/11/2026), en la que la regla eligió la referencia (a) porque ningún candidato le ganaba de forma significativa. Se escribió **antes de correr TabPFN y TabICL**: no se vio ningún resultado de esos modelos, ni en los pliegues ni en validación. La prueba 2024–2025 sigue cerrada, así que no es una desviación del protocolo de la prueba (§10 del diseño).

**Riesgo que se declara.** Cada candidato que se agrega después de ver resultados aumenta la chance de que alguno le gane a la referencia por azar. Las comparaciones múltiples no se corrigen (§9) [S]. Para limitar ese riesgo, los modelos nuevos no tienen hiperparámetros que elegir, se usan las cinco semillas y la exigencia es la misma de siempre: si un *transformer* resulta elegido, es porque ningún candidato más simple queda dentro del intervalo de su diferencia. En el informe, este cambio se declara junto con las adendas 01 y 02, con su fecha y su motivo, y se informa también qué habría elegido la regla con los ocho candidatos originales (la referencia (a)).

## 6. Etapas afectadas

| Etapa | Efecto |
|---|---|
| 2. Auditoría · 4. Tabla · 5. Referencia · 6. Ridge · 7. Árboles | Ninguno. Sus cifras siguen valiendo |
| 3. Diseño congelado | Se completa con esta adenda (§6, §6.2, §6.3, §9 y §10) |
| 8. Selección | Se corren los cuatro candidatos nuevos y se aplica la regla a los doce |
| 9. Prueba | Los doce candidatos se reentrenan con 2016–2023 (los *transformers*, con 2016–2023 como contexto) y se informan; P1 sigue siendo el elegido frente a la referencia (a) |
| 11. Prototipo y chatbot | Si el elegido fuera un *transformer*, el prototipo necesita el paquete y los pesos (o Colab); se resuelve en la etapa 11 |
| Informe | Declarar la adenda, las licencias (con la atribución que pide la licencia de TabPFN) y la justificación del M5 |

## 7. Referencias

- Hollmann, N., Müller, S., Purucker, L., *et al.* (2025). Accurate predictions on small data with a tabular foundation model. *Nature*. https://doi.org/10.1038/s41586-024-08328-6
- Qu, J., Holzmüller, D., Varoquaux, G. y Le Morvan, M. (2026). TabICLv2: A better, faster, scalable, and open tabular foundation model. arXiv:2602.11139.
- Grinsztajn, L., Oyallon, E. y Varoquaux, G. (2022). Why do tree-based models still outperform deep learning on typical tabular data? *NeurIPS Datasets and Benchmarks*. [referencia a verificar en `refs.bib`]
- Shmuel, A., Glickman, O. y Lazebnik, T. (2024). A comprehensive benchmark of machine and deep learning across diverse tabular datasets. arXiv:2408.14817.
- Prior Labs. TabPFN, repositorio y licencias: https://github.com/PriorLabs/TabPFN (consultado el 19/11/2026).
- soda-inria. TabICL, repositorio y licencia: https://github.com/soda-inria/tabicl (consultado el 19/11/2026).
