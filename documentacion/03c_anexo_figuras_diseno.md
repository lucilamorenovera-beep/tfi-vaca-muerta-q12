---
title: "Etapa 3 · Anexo gráfico del diseño congelado"
subtitle: "TFI · Producción de petróleo del primer año (Q12) de pozos horizontales nuevos de Vaca Muerta"
---

**Universidad Nacional de Cuyo · Facultad de Ingeniería · Diplomatura de Posgrado en Inteligencia Artificial**

**Estudiante:** Lucila Moreno · **Tutor:** Reynier Leyva La O · **Fecha:** 16 de noviembre de 2026

> **Declaración de uso de IA generativa (consigna §8).** Este anexo y sus figuras fueron generados con IA generativa (Claude, Anthropic), a pedido de la estudiante, a partir del diseño congelado (`03_diseno_congelado.md`), su adenda 01 y la tabla de la etapa 4. La estudiante revisa que las figuras representen fielmente las reglas y es responsable de su pertinencia.

## 1. Qué es este anexo

Las figuras van en este anexo aparte para no alterar el diseño congelado. **El anexo no cambia ninguna regla.** Muestra en forma gráfica tres partes del diseño y, en el Panel B de la §3, agrega una medición hecha el 16/11 con la tabla de la etapa 4, registrada en `ESTADO_ETAPAS.md`; la magnitud de esa comparación se ubica en la etapa 10, como prevé el diseño. Si una figura y el diseño no coincidieran, vale el diseño congelado con sus adendas vigentes.

## 2. Qué se sabe en cada momento (diseño, §4)

![Variables permitidas y prohibidas según el momento de la vida del pozo](../informe/figuras/F05_que_se_sabe_cuando.png)

La predicción se hace al terminar el pozo, antes de su primer mes de producción. Solo entra lo que se conoce en ese momento: ubicación, operadora, tipo de terminación, año y diseño de la fractura (§4.1). Todo lo que ocurre después es fuga de información y está prohibido (§4.2): la producción de cualquier mes, el tiempo efectivo, el sistema de extracción, el estado del pozo y las refracturas posteriores. La potencia se conoce al terminar el pozo, pero se excluye por calidad de datos: falta en 151 pozos, concentrados en dos operadoras.

## 3. Partición temporal frente a partición aleatoria (diseño, §5 y §6.3)

![Partición por año, pliegues internos y prueba única, frente a una partición aleatoria](../informe/figuras/F06_particion_temporal_vs_aleatoria.png)

**Panel A.** La partición del TFI por año de primera producción (§5), la elección de hiperparámetros con dos pliegues internos, que no usan 2023 (§6.3), la selección en validación 2023 (§9) y la prueba única con reentrenamiento en 2016–2023 (§10).

**Panel B.** Una partición aleatoria como la de `train_test_split` (M4, Parte 2) mezcla años: entrena con pozos de 2023 para predecir pozos de 2016. Además deja pozos del mismo PAD a los dos lados. Con la tabla de la etapa 4 se midió cuánto pasa esto [V]: en un sorteo de 2016–2023 (200 repeticiones, 23,5 % a validación, semilla 2026), el **90,9 %** de los pozos de validación tiene un vecino de PAD en entrenamiento. Con la partición por año son **6 de 232** (2,6 %). Es la razón 3 de la §5.1 («pozos contemporáneos y vecinos están correlacionados»), medida con los datos.

## 4. Pipeline común (diseño, §6.2, y adenda 01)

![Pipeline común y qué aprende cada paso](../resultados/diseno/03_pipeline.png)

El pipeline tiene los pasos del §6.2, en ese orden: agrupación «otras», imputación por mediana, `StandardScaler` (solo Ridge), one-hot y modelo. Cada paso **aprende algo en `.fit()`** (una mediana, una media y un desvío, una lista de categorías, coeficientes o árboles), y ese aprendizaje usa **solo** los pozos de entrenamiento del ajuste. Sobre validación o prueba, `.predict()` aplica lo aprendido sin recalcular nada. Así ninguna transformación se ajusta con datos de validación o prueba, que es la condición para avanzar de la etapa 6.

La adenda 01 (13/11/2026) agrega un filtro antes del ajuste: los pozos con `arranque_irregular` no se usan para ajustar, pero se siguen evaluando. Las dos formas del objetivo (§3.2) se ven al final: el modelo aprende log(Q12) o log(Q12 / rama), y la predicción vuelve a m³ con exp(·), multiplicada por la rama en la forma (b).

## 5. Archivos

```text
vm/
  documentacion/03c_anexo_figuras_diseno.md          este anexo
  informe/figuras/F05_que_se_sabe_cuando.png         figura de la §2
  informe/figuras/F06_particion_temporal_vs_aleatoria.png   figura de la §3
  resultados/diseno/03_pipeline.png                  figura de la §4
  src/figuras_defensa/   y   src/figuras_entregables/      código que las genera
```
