---
title: "Etapa 5 · Referencia por área"
subtitle: "TFI · Producción de petróleo del primer año (Q12) de pozos horizontales nuevos de Vaca Muerta"
---

**Universidad Nacional de Cuyo · Facultad de Ingeniería · Diplomatura de Posgrado en Inteligencia Artificial**

**Estudiante:** Lucila Moreno · **Tutor:** Reynier Leyva La O · **Fecha:** 13 de noviembre de 2026

> **Declaración de uso de IA generativa (consigna §8).** Este documento, el script `src/05_referencia.py` y los archivos de `resultados/validacion/` fueron generados con IA generativa (Claude, Anthropic), sobre `datos/procesados/tabla_pozos.csv` (huella SHA-256 verificada antes de leer) y las reglas del diseño congelado (etapa 3, §6.1). El cálculo se controla con la verificación manual del pozo 163524 (§4), reproducible con el script; la estudiante es responsable de su pertinencia. **Figuras agregadas el 16/11/2026** (generadas con IA con `src/figuras_entregables/`, a pedido de la estudiante): no cambian ninguna cifra, regla ni decisión de la etapa.

**Marcas:** [V] verificado con los datos; [S] supuesto o criterio propio.

## 1. Objetivo

Tener una predicción sin aprendizaje automático —la mediana de Q12 por área, calculada solo con entrenamiento— que funcione como una curva tipo simple: la aproximación que ya usaría alguien en la práctica sin un modelo, y contra la que se mide el aporte real de Ridge, Random Forest y LightGBM (valor de la información, M4).

## 2. Método [V]

1. Mediana de `q12_m3` por `area`, calculada **solo** con los 755 pozos de entrenamiento (2016–2022).
2. **Regla de respaldo** (diseño congelado, §6.1, fijada en la etapa 3): si un área tiene menos de 5 pozos de entrenamiento, se usa la mediana de **todo** el entrenamiento en lugar de la del área. La regla alcanza a las 15 áreas con menos de 5 pozos de entrenamiento (lista en `referencia_resumen.json`) y a 4 áreas de validación que no tienen ningún pozo de entrenamiento (`AGUA DEL CAJON`, `AGUILA MORA`, `LOMA AMARILLA SUR`, `LOMA JARILLOSA ESTE`). En total, 17 de los 232 pozos de validación (7,3 %) se predijeron con la mediana general de entrenamiento (32.612,05 m³).
3. Se predicen los 232 pozos de validación (2023) con esa tabla de medianas. **No se usa ninguna fila de prueba** (2024–2025) en ningún paso.
4. Métricas del diseño congelado (§6): MAE en m³, mediana del error absoluto, mediana del error relativo, sesgo medio (predicción − observado) y R² como dato secundario.

## 3. Resultados [V]

| Métrica | Valor |
|---|---:|
| Pozos evaluados (validación 2023) | 232 |
| Pozos resueltos por respaldo | 17 (7,3 %) |
| **MAE** | **10.698,30 m³** |
| Mediana del error absoluto | 8.978,12 m³ |
| Mediana del error relativo | 24,7 % |
| Sesgo medio (predicción − observado) | −3.025,41 m³ |
| R² | −0,033 |

El sesgo medio negativo indica que la referencia, en promedio, **subestima** levemente la producción de 2023. El R² apenas negativo significa que, en el conjunto de validación, predecir con la mediana del área no reduce el error cuadrático frente a predecir directamente el promedio general de validación: la dispersión dentro de cada área es grande. Esto no invalida la referencia —su objetivo es representar la práctica actual, no minimizar el error cuadrático— pero marca una vara modesta: superarla en MAE es la condición mínima para que los modelos de aprendizaje automático de las etapas siguientes aporten valor.

![Referencia por área: predicho vs. observado, validación 2023](../resultados/validacion/05_predicho_vs_observado.png)

**Lectura del gráfico [V].** Las predicciones se agrupan en bandas horizontales: cada banda es la mediana fija de un área (o la mediana general, triángulos naranjas, para las áreas con respaldo). La nube de puntos está lejos de la diagonal «predicción = observado» en ambas direcciones, lo que visualiza por qué el R² dio negativo: dentro de cada banda (cada área) hay pozos que produjeron mucho menos y mucho más que la mediana que les tocó.

![Distribución del error de la referencia](../resultados/validacion/05_error_histograma.png)

**Lectura [V].** El error se reparte a los dos lados del cero, con más pozos subestimados (132) que sobrestimados (100): de ahí el sesgo medio de −3.025 m³. La cola izquierda es más larga que la derecha (mínimo −86.897 m³, fuera del gráfico; máximo +31.475 m³): son pozos de 2023 que produjeron mucho más que la mediana de su área. Los pozos resueltos por respaldo (naranja) tienen, en promedio, errores más grandes (ver la figura siguiente).

![MAE de la referencia por área](../resultados/validacion/05_mae_por_area.png)

**Lectura [V].** El error se concentra en pocas áreas. Las dos áreas individuales de MAE más alto (excluido el grupo de respaldo; Sierras Blancas, 4 pozos, y Bandurria Centro, 2 pozos) son áreas donde los pozos de 2023 produjeron mucho más que la mediana de su área en entrenamiento: todos subestimados. El grupo de respaldo (17 pozos) tiene un MAE de 19.164 m³, casi el doble del total. En Loma Campana, el área con más pozos de validación (44), la referencia subestima en promedio 10.701 m³. Con tan pocos pozos por área, estas cifras sirven para ubicar el error, no para comparar áreas.

## 4. Verificación manual de un pozo [V]

**Pozo:** `idpozo` 163524 (`XOM.Nq.BdC-47(h)`), área **Bajo del Choique - La Invernada**, validación 2023.

- Esa área tiene 12 pozos de entrenamiento (por encima del umbral de respaldo), con Q12 (m³) ordenados: 6593,53 · 24.976,53 · 52.787,72 · 62.110,52 · 63.324,84 · 64.613,10 · 66.624,04 · 69.369,22 · 72.670,56 · 90.247,90 · 94.675,52 · 125.136,15.
- Con 12 valores, la mediana es el promedio de los dos centrales (64.613,10 y 66.624,04): **65.618,57 m³** ✓, coincide con la predicción registrada en la tabla.
- Observado: 73.709,83 m³. Error: −8.091,26 m³ (11,0 % relativo), por debajo de la mediana de error relativo del conjunto (24,7 %).

## 5. Por qué esta referencia es aproximada [S]

Esta mediana por área representa la práctica actual **de forma aproximada**, no la de una empresa concreta, por tres razones:

1. **Mezcla operadoras.** Cada área suele tener una operadora dominante (YPF en la mayoría), pero la mediana no distingue diseños de fractura por operadora, que es donde está buena parte de la variación (etapa 4, §6.1 y hallazgo pendiente para la etapa 8).
2. **No sigue la deriva tecnológica.** Usa pozos de entrenamiento de 2016 a 2022 para predecir 2023, pero el diseño de fractura (rama, arena, etapas) cambió todos los años (etapa 4, §8): la mediana del área no captura que los pozos nuevos suelen tener ramas más largas y más intensidad.
3. **No usa el diseño del pozo.** Dos pozos en la misma área con ramas muy distintas reciben la misma predicción. Es exactamente lo que los modelos de las etapas 6 a 8 deberían mejorar, al incorporar rama, etapas, arena, agua y presión como entradas.

![Dispersión de Q12 dentro de cada área](../informe/figuras/F11_referencia_dispersion_por_area.png)

**Lectura [V].** Dentro de cada área, Q12 varía varias veces entre pozos, y los pozos de 2023 (círculos verdes) no se agrupan alrededor de la mediana del área (línea negra). Una sola cifra por área no puede seguir esa variación: es la razón 3 de esta lista vista en los datos.

## 6. Relación con la Diplomatura

- **M4, valor de la información (VoI):** esta referencia es la decisión «sin modelo» con la que se mide el aporte de Ridge, Random Forest y LightGBM en las etapas siguientes.
- **M4, métricas de regresión:** el R² apenas negativo muestra que MAE y R² pueden dar lecturas distintas de qué tan bien funciona un modelo (R² mide error cuadrático relativo al promedio; MAE, error absoluto en las unidades del problema). Por eso el diseño fija de antemano cuál manda: MAE como métrica principal, R² solo como dato secundario (diseño congelado, etapa 3, §6).

## 7. Condición para avanzar

> «Puedes explicar por qué esta referencia representa la práctica actual de forma aproximada y no la de una empresa concreta.»

Ver §5. La referencia queda calculada y evaluada en validación 2023; ningún dato de prueba (2024–2025) se usó en este cálculo.

## 8. Archivos de la etapa

```text
vm/
  src/05_referencia.py                      script de cálculo (verifica SHA-256 antes de leer)
  resultados/validacion/referencia.csv      predicción y observado por pozo de validación
  resultados/validacion/referencia_metricas.csv
  resultados/validacion/referencia_resumen.json
  resultados/validacion/05_predicho_vs_observado.png
  resultados/validacion/05_error_histograma.png  figuras agregadas el 16/11/2026
  resultados/validacion/05_mae_por_area.png       (src/figuras_entregables/)
  informe/figuras/F11_referencia_dispersion_por_area.png
```

`referencia.csv` sigue el formato mínimo del plan: `idpozo` (identificador de `tabla_pozos.csv`) cumple el campo «pozo», y se agrega `sigla` como nombre legible.
