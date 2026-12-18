---
title: "Etapa 3 · Adenda 01 al diseño congelado"
subtitle: "TFI · Producción de petróleo del primer año (Q12) de pozos horizontales nuevos de Vaca Muerta"
---

**Universidad Nacional de Cuyo · Facultad de Ingeniería · Diplomatura de Posgrado en Inteligencia Artificial**

**Estudiante:** Lucila Moreno · **Tutor:** Reynier Leyva La O

**Fecha:** 13/11/2026, durante la etapa 6 · **Aprobada por la estudiante:** 13/11/2026 · **Antes de abrir la prueba:** sí (la prueba 2024–2025 sigue cerrada).

> **Declaración de uso de IA generativa (consigna §8).** Esta adenda fue generada con IA generativa (Claude, Anthropic) a partir de los resultados de la etapa 6. La decisión de aplicarla la tomó la estudiante. Es responsable de su pertinencia.

**Marcas:** [V] verificado con los datos; [S] supuesto o criterio propio; [D] decisión de la estudiante.

## 1. Qué es esta adenda

El diseño congelado (`03_diseno_congelado.md`, huella `c90d13b0…`) **no se edita**: su huella tiene que seguir coincidiendo. Este documento agrega una regla que cambia lo que dice el §3.1. Donde los dos documentos difieren, vale esta adenda. El cambio está registrado en `ESTADO_ETAPAS.md`, en el registro de cambios en etapas terminadas.

## 2. El cambio

| | Diseño congelado (§3.1 y §6.2) | Con la adenda 01 |
|---|---|---|
| Pozos con `arranque_irregular`, es decir, con 6 o más de sus primeros 12 meses en cero (bandera de la auditoría, R-D7) | Entran al ajuste de los modelos como cualquier otro pozo («no se excluye ningún pozo por su producción») | **Se excluyen solo del ajuste** de Ridge, Random Forest y LightGBM, en las dos formas del objetivo. Esto vale para los pliegues internos de hiperparámetros (§6.3), para el ajuste con 2016–2022 y para el ajuste con 2016–2023 de la prueba |

**Qué no cambia:**

- la población (1606 pozos) y la partición;
- **la evaluación**: todos los pozos de validación y de prueba se evalúan, incluidos los que tienen la bandera. Los pozos de 2021 y 2022 también se evalúan todos en los pliegues;
- la referencia por área (etapa 5). La mediana ya es robusta a esos pozos, así que se mantiene como se calculó, con todos los pozos de entrenamiento;
- el cálculo de Q12, las variables, los hiperparámetros, las métricas, el bootstrap y la regla de selección.

**Cuántos pozos afecta [V]:** 8 de los 755 de entrenamiento (todos de 2017 a 2019), 1 de validación (se evalúa igual) y los de prueba que tengan la bandera (se evalúan igual; no se cuentan para no mirar la prueba).

## 3. Por qué

1. **El problema está en la escala log.** El objetivo es log(Q12) (§3.2). Un pozo que estuvo parado 9 de sus 12 meses tiene un Q12 de 93 m³, cuando un pozo típico supera los 30.000 m³. En la escala log, ese pozo queda a más de 5 unidades del resto. Con el modelo vigente, los 10 pozos de Q12 más bajo concentran el 44,7 % de la suma de residuos al cuadrado del entrenamiento en log (39,1 % con el diseño original), y solo el 2,4 % del error absoluto en m³ [V]. Ridge minimiza el error cuadrático en log, así que esos pocos pozos tiran de los coeficientes.
2. **La causa no se puede predecir con las entradas.** Un pozo parado durante meses responde a una decisión o a un problema operativo posterior a la terminación, por ejemplo falta de instalaciones o un cierre, no al diseño de la fractura. El modelo no tiene forma de anticiparlo, así que aprender de esos pozos solo agrega ruido [S].
3. **La evidencia sale de los años de entrenamiento.** En los pliegues internos (2021 y 2022, §6.3), sacar del ajuste los pozos con la bandera baja el MAE promedio de 10.030,7 a 9.386,4 m³ (−6,4 %), y el `alpha` elegido sigue siendo 100 [V]. Esa comparación no usa 2023.
4. **Se usa una bandera definida antes de modelar.** `arranque_irregular` se fijó en la auditoría (etapa 2) con un umbral de 6 meses. No es un corte elegido mirando los errores. Se descartó la alternativa de sacar «los 10 pozos más bajos», que mejoraba un poco más los pliegues (9.159,4 m³), porque es un corte arbitrario elegido mirando los residuos.

## 4. Declaración de transparencia

Cuando se propuso el cambio ya se había visto el MAE de Ridge en validación 2023 con el diseño original (11.389,3 m³). Con la adenda da 11.272,1 m³. El cambio se fundamenta en los pliegues y en la bandera previa, no en ese número. De todos modos, **se declara en el informe como una modificación posterior a ver la validación de Ridge (a)**. La prueba 2024–2025 sigue cerrada, así que no es una desviación del protocolo de la prueba (§10 del diseño).

## 5. Etapas afectadas

| Etapa | Efecto |
|---|---|
| 2. Auditoría | Ninguno. La bandera ya existía y la regla R-D7 (los ceros cuentan como meses) sigue vigente para calcular Q12 |
| 3. Diseño congelado | Se completa con esta adenda (§3.1 y §6.2) |
| 4. Tabla | Ninguno. La columna `arranque_irregular` ya está en la tabla |
| 5. Referencia | Ninguno |
| 6. Ridge | Se aplica desde esta etapa |
| 7 a 9 | Tienen que aplicar la misma exclusión del ajuste (`para_ajuste` en `src/06_ridge.py`) |
