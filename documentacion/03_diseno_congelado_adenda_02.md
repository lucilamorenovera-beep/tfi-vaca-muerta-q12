---
title: "Etapa 3 · Adenda 02 al diseño congelado"
subtitle: "TFI · Producción de petróleo del primer año (Q12) de pozos horizontales nuevos de Vaca Muerta"
---

**Universidad Nacional de Cuyo · Facultad de Ingeniería · Diplomatura de Posgrado en Inteligencia Artificial**

**Estudiante:** Lucila Moreno · **Tutor:** Reynier Leyva La O

**Fecha:** 17/11/2026, antes de empezar la etapa 7 · **Aprobada por la estudiante:** 17/11/2026 · **Antes de abrir la prueba:** sí (la prueba 2024–2025 sigue cerrada) · **Antes de entrenar Random Forest y LightGBM:** sí.

> **Declaración de uso de IA generativa (consigna §8).** Esta adenda fue generada con IA generativa (Claude, Anthropic) a partir de una devolución del tutor en la tutoría del 17/11/2026. La decisión de aplicarla la tomó la estudiante. Es responsable de su pertinencia.

**Marcas:** [V] verificado con los datos; [S] supuesto o criterio propio; [D] decisión de la estudiante.

## 1. Qué es esta adenda

El diseño congelado (`03_diseno_congelado.md`, huella `c90d13b0…`) y la adenda 01 (`03_diseno_congelado_adenda_01.md`, huella `4bfb4ffd…`) **no se editan**: sus huellas tienen que seguir coincidiendo. Este documento cambia lo que dicen el §6.3, el §6.4, el §9 y el §10 del diseño sobre las semillas. Donde los documentos difieren, vale esta adenda. La adenda 01 sigue vigente sin cambios. El cambio está registrado en `ESTADO_ETAPAS.md`, en el registro de cambios en etapas terminadas.

## 2. El cambio

| | Diseño congelado (§6.3, §6.4, §9 y §10) | Con la adenda 02 |
|---|---|---|
| Semillas de Random Forest y LightGBM | Se entrena con la **semilla 0**. Las semillas 1 a 4 se usan **solo para informar** la variabilidad del MAE de validación y no cambian la selección | Cada configuración se entrena **con las cinco semillas (0 a 4)**, `random_state` = 0, 1, 2, 3 y 4. Todas las decisiones usan el **MAE promedio de las cinco semillas** |
| Elección de hiperparámetros (§6.3) | Menor MAE promedio de los dos pliegues, con la semilla 0 | Menor MAE promedio de los dos pliegues **y de las cinco semillas** (10 valores por configuración) |
| Ganador por MAE (§9, paso 1) | Menor MAE en validación 2023, con la semilla 0 | Menor **MAE promedio de las cinco semillas** en validación 2023 |
| Bootstrap por PAD (§8.3), en la selección (§9, paso 3) y en la prueba (§10, paso 3) | Diferencia de MAE entre dos modelos, con la semilla 0 | Diferencia del **MAE promedio de las cinco semillas** entre dos modelos, calculada sobre los mismos PAD sorteados en cada réplica |
| Prueba final (§10) | Los candidatos se reentrenan con 2016–2023 con la semilla 0 | Se reentrenan con 2016–2023 **con las cinco semillas**. El resultado principal (P1) es el MAE promedio de las cinco semillas del modelo elegido frente a la referencia |

**Cómo se calcula el bootstrap con cinco semillas.** En cada una de las 2000 réplicas se sortean PAD con reposición, igual que en el §8.3. Con esos mismos pozos se calcula el MAE de cada semilla del modelo A, se promedian las cinco y se resta el MAE del modelo B (promediado de la misma forma si también tiene semillas). El intervalo del 95 % y la regla de significancia no cambian. Se promedian los **MAE** de las cinco semillas, no las predicciones: así se evalúa el modelo tal como se entrena, y no un conjunto de cinco modelos combinados [S].

**Qué se informa además (descriptivo, no cambia la elección):**

- el MAE de cada semilla, su media y su desvío, para cada modelo y forma del objetivo;
- el bootstrap de cada semilla por separado frente a la referencia, y en cuántas de las cinco la diferencia es significativa. Si un modelo le gana a la referencia con algunas semillas y no con otras, se informa así: la ventaja no es estable.

**Qué no cambia:**

- la población (1606 pozos), la partición, las variables, el objetivo, el pipeline y las listas de hiperparámetros;
- la adenda 01 (los pozos con `arranque_irregular` siguen fuera del ajuste y dentro de la evaluación);
- la semilla del bootstrap (`default_rng(2026)`), las 2000 réplicas y el umbral de rama larga (3143 m);
- el orden de simplicidad y el resto de la regla de selección.

**Ridge y la referencia por área.** No tienen ningún paso aleatorio: con cualquier semilla dan exactamente las mismas predicciones [S]. Su MAE promedio de las cinco semillas es igual a su MAE único, así que la etapa 5 y la etapa 6 **no se rehacen**. En las comparaciones con Random Forest y LightGBM se usan tal como están.

## 3. Por qué

1. **Lo pidió el tutor.** En la tutoría del 17/11/2026, el tutor pidió usar al menos cinco semillas por modelo para comparar, de modo que la conclusión no dependa de una sola semilla [D].
2. **Con una sola semilla, la elección puede depender del azar.** Random Forest y LightGBM sortean pozos y variables al entrenar. Con la semilla 0, un modelo podría ganarle a la referencia por suerte y perderle con otra semilla. Con el diseño congelado, ese resultado de la semilla 0 decidía igual y las otras semillas solo se informaban. Con el promedio, la decisión refleja el desempeño típico del modelo [S].
3. **Es coherente con el resto del diseño.** El error de validación ya se trata como una variable aleatoria (M4, Parte 3) y el bootstrap mide cuánto varía con otros pozos. Las cinco semillas agregan la otra fuente de variación: la del propio entrenamiento.
4. **Es más prudente.** Si un modelo le gana a la referencia en algunas semillas y en otras no, el promedio queda cerca de la referencia y el bootstrap no da la diferencia como significativa. La regla elige entonces el modelo más simple, que es la conclusión correcta cuando la ventaja no es estable.

## 4. Declaración de transparencia

Esta adenda se escribió **antes de entrenar Random Forest y LightGBM**: no se vio ningún resultado de esos modelos, ni en los pliegues ni en validación. Ya se conocía el resultado de Ridge (a) en validación 2023, pero Ridge no tiene pasos aleatorios y su resultado no cambia con esta adenda. La prueba 2024–2025 sigue cerrada, así que no es una desviación del protocolo de la prueba (§10 del diseño). Se declara en el informe junto con la adenda 01.

## 5. Etapas afectadas

| Etapa | Efecto |
|---|---|
| 2. Auditoría | Ninguno |
| 3. Diseño congelado | Se completa con esta adenda (§6.3, §6.4, §9 y §10) |
| 4. Tabla | Ninguno |
| 5. Referencia | Ninguno (no tiene pasos aleatorios) |
| 6. Ridge | Ninguno (no tiene pasos aleatorios). Sus cifras siguen valiendo |
| 7. Random Forest y LightGBM | Se aplica desde esta etapa: hiperparámetros y validación con las cinco semillas |
| 8. Selección | Ganador y bootstrap con el MAE promedio de las cinco semillas; se informa el resultado por semilla |
| 9. Prueba | Reentrenamiento con las cinco semillas; P1 con el MAE promedio |
| 11. Prototipo | Pendiente definir cómo predice el prototipo un pozo nuevo con cinco semillas (por ejemplo, la mediana de las cinco predicciones). Se decide en la etapa 11 y se declara |
