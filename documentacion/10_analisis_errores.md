---
title: "Etapa 10 · Análisis de errores: dónde falla el modelo"
subtitle: "TFI · Producción de petróleo del primer año (Q12) de pozos horizontales nuevos de Vaca Muerta"
---

**Universidad Nacional de Cuyo · Facultad de Ingeniería · Diplomatura de Posgrado en Inteligencia Artificial**

**Estudiante:** Lucila Moreno · **Tutor:** Reynier Leyva La O · **Fecha:** 20/11/2026

> **Declaración de uso de IA generativa (consigna §8).** Este documento, los scripts `src/10_analisis_errores.py`, `src/10_particion_aleatoria.py`, `src/10_permutacion.py`, `src/10_p3_reentrenamiento.py` y `src/10_tablas_complementarias.py`, el notebook `notebooks/10_analisis_colab.ipynb`, los gráficos y los archivos de `resultados/analisis/` y las figuras de defensa F16 y F17 fueron generados con IA generativa (Claude, Anthropic). Claude ejecutó los scripts en su entorno para la referencia, Ridge y Random Forest. Lucila corrió en Google Colab, sin cambios, los análisis de TabPFN (a) (20/11/2026). Claude verificó con código independiente las cifras principales, y OpenCode (modelo Hy4 Flash) hizo una revisión cruzada con código propio que reprodujo todas las tablas (20/11/2026; solo motivó correcciones de redacción y trazabilidad, sin cambio de cifras). Se trabajó con `datos/procesados/tabla_pozos.csv`, `config/08_modelo_final.json` y `resultados/prueba/predicciones.csv`, con sus huellas SHA-256 verificadas antes de leer (qué script verifica cada una, en la §2). La estudiante es responsable de su pertinencia.

**Marcas:** [V] verificado con los datos; [S] supuesto o interpretación; [D] decisión de la estudiante.

## 1. Objetivo y resultado en pocas líneas

La etapa 9 dio un número por modelo. Esta etapa busca **en qué pozos se equivocan los modelos y por qué**. No se elige ni se cambia nada: casi todo sale de las predicciones guardadas en la etapa 9. Solo se reentrena para tres análisis descriptivos: la importancia por permutación, la comparación con una partición aleatoria y la P3.

**Resultados principales**

1. **Por qué empeora la referencia en 2025.** La mediana por área no sabe que los pozos nuevos son más largos. Su error depende de cuánto más larga es la rama del pozo que la típica de su área (correlación −0,45). En 2025 los pozos son un 27 % más largos que la mediana de su área; en 2024, un 15 % [V].
2. **Los pozos «de respaldo» no explican el problema.** La etapa 9 suponía que los 126 pozos resueltos con la mediana general explicaban parte del peor desempeño de la referencia. No es así: en ellos la referencia se equivoca *menos* (12.281 m³) que en el resto (13.293 m³) [V].
3. **Todos los modelos comprimen las predicciones hacia el medio.** Sobrestiman los pozos flojos y subestiman los muy buenos. TabPFN (a) subestima en 17 mil m³ al quinto más productivo [V].
4. **El modelo sirve** para los pozos típicos: de YPF, con rama entre 2000 y 4000 m, en áreas con 5 pozos previos o más y sin meses en cero. Son 254 pozos de prueba: ahí TabPFN (a) tiene un error de 8.815 m³ y el 57 % de los pozos cae dentro de ±25 % (la referencia, 11.221 m³ y 48 %) [V]. **No sirve**:
   - para ramas mayores que las de entrenamiento: el error se duplica;
   - para pozos que paran varios meses;
   - para áreas nuevas y operadoras con pocos pozos o prácticas distintas;
   - para los pozos excepcionales (§13).
5. **La partición aleatoria engaña.** Con un `train_test_split` como el de clase, Random Forest parecería ganarle a la curva tipo por 3,6 mil m³, con un R² de 0,55. Con la partición temporal, que es la situación real, la ventaja en 2023 fue de 0,7 mil m³ y el R² de 0,17. Con TabPFN (a) pasa lo mismo: la ventaja va de 1,2 a 4,0 mil m³ y el R² de 0,23 a 0,59 [V].
6. **P3.** Reentrenar cada año ayuda sobre todo a la referencia (−1.263 m³ en los pozos de 2025) y, en menor medida, a TabPFN (a) (−815 m³) y Random Forest (a) (−687 m³); las tres diferencias son significativas. En los modelos que predicen por metro la ganancia es chica y no significativa [V].

## 2. Cómo se hizo

| Análisis | Fuente | Modelos | Entorno |
|---|---|---|---|
| §3 a §8: dispersión, sesgo, rama, operadora, respaldo, peores pozos | `predicciones.csv` de la etapa 9, sin reentrenar | los doce | Claude |
| §9: importancia por permutación | reentrenados con 2016–2023 como en la etapa 9, evaluados en la prueba | Random Forest (a), Ridge (b) en Claude; TabPFN (a) en Colab | Claude / Colab (Lucila) |
| §10: partición aleatoria frente a temporal | solo 2016–2023, 50 repeticiones | referencia (a), Ridge (a) y (b), Random Forest (a) en Claude; TabPFN (a) en Colab, 20 repeticiones | Claude / Colab (Lucila) |
| §11: P3 | 2016–2023 frente a 2016–2024, evaluados en 2025 | referencia (a), Ridge (b), Random Forest (a) y (b) en Claude; TabPFN (a) en Colab | Claude / Colab (Lucila) |

Antes de leer, los scripts que reentrenan (`10_particion_aleatoria.py`, `10_permutacion.py` y `10_p3_reentrenamiento.py`) verifican la huella de la tabla (`ea6b1ec6…`) y la de la configuración (`c13a7173…`); no usan `predicciones.csv`. `10_analisis_errores.py`, que no reentrena ni lee la configuración, verifica la huella de la tabla y la de `predicciones.csv` (`d982059c…`) contra el sello de la etapa 9 (`09_apertura.json`). Los hiperparámetros son los fijados en la etapa 8 y la adenda 01 se aplica en todos los ajustes. Se mantienen las convenciones del diseño:

- el MAE de un modelo con semillas es el promedio de los MAE de las cinco semillas;
- el sesgo es la predicción menos lo observado;
- el bootstrap es por PAD, con 2000 réplicas y la semilla 2026.

En los gráficos de dispersión y en las tablas de pozos se usa la predicción promedio de las semillas.

**Controles** [V]:

- El análisis reproduce el MAE de la referencia (a) de la etapa 9 (13.087 m³).
- La partición temporal reproduce la validación 2023 de la etapa 8: referencia 10.698,3, Ridge (a) 11.272,1 y Ridge (b) 10.209,7 m³.
- La P3 reproduce el MAE de 2025 de la etapa 9 en la referencia (14.853) y en Ridge (b) (11.641).
- Random Forest reentrenado en el entorno de Claude (scikit-learn 1.9.1) da en la prueba 10.501 m³, frente a 10.481 m³ en Colab (scikit-learn 1.6.1). Es la misma diferencia por versión que ya se vio en la etapa 7 (0,2 %). Las cifras de la etapa 9 siguen siendo las oficiales.
- TabPFN (a) en Colab (GPU T4, TabPFN 10.2.0, las versiones de la etapa 9) reproduce exactamente su MAE de la prueba (10.488,4 m³) y, en la P3, el de 2025 (11.411,0 frente a 11.409,7 m³). En la partición temporal, con la semilla 0, da 9.531 m³, frente al promedio de cinco semillas de la etapa 8 (9.477). Los tres controles dieron `[OK]`.

**Una verificación independiente.** Con código aparte, Claude recalculó estas cifras y todas coinciden [V]:

- el MAE de la referencia en los pozos de respaldo y en el resto;
- la correlación de la §5.2;
- la cantidad de pozos de respaldo de 2025;
- la diferencia de la P3 en la referencia;
- los porcentajes dentro de ±25 %;
- el error de los 9 pozos de rama extrema;
- el MAE de Random Forest en los mismos pozos de 2023 de la §10.

## 3. Predicho frente a observado

![Predicho frente a observado por año: referencia (a) y TabPFN (a)](../resultados/analisis/10_predicho_vs_observado.png)

**Lectura.** Cada punto es un pozo de prueba. Si el modelo acertara, todos los puntos caerían sobre la diagonal; la banda gris marca un error de ±25 %.

- **La referencia** (arriba) dibuja bandas horizontales: predice el mismo valor para todos los pozos de un área, rindan lo que rindan.
- **TabPFN (a)** (abajo) forma una nube inclinada: distingue algo entre pozos.

Pero ni siquiera TabPFN sigue la diagonal. Sus predicciones ocupan un rango más angosto que los observados: entre los percentiles 5 y 95 van de 22 a 56 mil m³, mientras que los observados van de 16 a 65 mil m³. Los pozos de la izquierda (flojos) quedan por encima de la diagonal y los de la derecha (muy productivos) por debajo.

| Modelo | Año | Dentro de ±25 % | Dentro de ±50 % | Más del doble o menos de la mitad |
|---|---|---|---|---|
| Referencia (a) | 2024 | 56 % | 80 % | 12 % |
| TabPFN (a) | 2024 | 61 % | 86 % | 5 % |
| Referencia (a) | 2025 | 38 % | 73 % | 17 % |
| TabPFN (a) | 2025 | 52 % | 79 % | 9 % |

Archivo: `10_predicho_vs_observado.csv` [V].

**La compresión hacia el medio, en números** [V]:

| Quinto de pozos según su Q12 observado | Q12 observado (mediana) | Sesgo de la referencia (a) | Sesgo de TabPFN (a) | Sesgo de RF (b) |
|---|---|---|---|---|
| 1.º (los más flojos) | 21.127 | +17.098 | +12.469 | +14.232 |
| 3.º (los del medio) | 37.370 | −1.599 | +1.544 | +2.709 |
| 5.º (los más productivos) | 58.326 | −25.576 | −16.992 | −15.427 |

Valores en m³. Archivo: `10_compresion_quintiles.csv` (los cinco quintos). Es la *regresión a la media* que se espera de un modelo con mucho error irreducible (M4, Parte 1). Si las entradas no alcanzan para saber qué pozo va a ser excepcional, la mejor apuesta para minimizar el error es acercarse al valor típico. Los modelos de aprendizaje comprimen menos que la referencia, pero comprimen. **Consecuencia práctica:** el modelo no sirve para detectar los pozos excepcionales, ni los muy buenos ni los muy malos [S].

## 4. Sesgo por año

![Sesgo medio y mediana del error por año](../resultados/analisis/10_sesgo_por_anio.png)

| Modelo | 2023 (validación) | 2024 | 2025 |
|---|---|---|---|
| Referencia (a) | −3.025 | −828 | −4.199 |
| Ridge (a) | +6.605 | +4.138 | +7.797 |
| Ridge (b) | +4.612 | +2.530 | +3.538 |
| Random Forest (a) | +4.339 | +940 | −211 |
| LightGBM (a) | +5.132 | +217 | −1.827 |
| TabPFN (a) | +3.756 | +382 | −1.087 |

Sesgo medio en m³ (> 0 sobrestima). Los modelos de 2023 se entrenaron con 2016–2022; los de 2024 y 2025, con 2016–2023. Archivo: `10_sesgo_por_anio.csv` (los doce modelos) [V].

**Lectura.** Hay tres comportamientos:

1. **Árboles y modelos fundacionales: el sesgo se corrige al sumar 2023.** En 2023 sobrestimaban entre 3,8 y 5,1 mil m³; en la prueba quedan cerca de cero. La causa está en los datos: la producción por metro de rama tuvo su pico en 2019–2020 (16,0 y 16,6 m³/m de mediana) y después bajó: 15,3 en 2022, 14,4 en 2023, 13,0 en 2024 y 12,8 en 2025 [V]. Los modelos entrenados hasta 2022 aprendieron la productividad alta del pico. Al sumar 2023 al entrenamiento, ven la caída y dejan de sobrestimar. Que los árboles traten todos los años nuevos «como el último visto» (etapa 7) aquí ayuda: no proyectan ninguna tendencia.
2. **Ridge (a): sobrestima siempre, y más en 2025.** El modelo lineal en log extrapola la relación con la rama: cuanto más larga, más sobrestima (§5). En 2025 las ramas son más largas y el sesgo sube a +7,8 mil m³. La forma (b) reduce el problema a la mitad (+3,5 mil m³), pero no lo elimina. El efecto del coeficiente del año no se puede separar con estos datos, porque la prueba tiene solo dos años consecutivos (ver también §9) [S].
3. **Referencia (a): subestima, y más en 2025.** La mediana del error pasa de −0,4 mil m³ en 2024 a −4,5 mil m³ en 2025. La causa se explica en la §5.2.

## 5. Error según la longitud de la rama

### 5.1 Por tramos

![MAE y sesgo por tramo de rama](../resultados/analisis/10_error_por_rama.png)

**Lectura.** Entre 2000 y 4000 m de rama, donde está la mayoría de los pozos (545 de 619), los modelos flexibles y Ridge (b) tienen un error parejo, de 8,4 a 10,8 mil m³. La referencia (a) empeora a medida que la rama crece y su sesgo cambia de signo:

- sobrestima los pozos cortos (+4,2 mil m³ por debajo de 2000 m);
- subestima los largos: −9,6 mil m³ entre 3500 y 4000 m y −22 mil m³ entre 4000 y 4477 m.

Ridge (a) hace lo opuesto: sobrestima cada vez más (+19 mil m³ entre 4000 y 4477 m). Las formas (b) de la referencia y de Ridge reparan la mayor parte de ese problema en las ramas largas (ver P2 en la etapa 9) [V].

### 5.2 Por qué la referencia subestima 2025: la rama relativa al área

![Sesgo según la rama del pozo relativa a la mediana de su área](../resultados/analisis/10_referencia_rama_relativa.png)

Para los 493 pozos de prueba cuya área tiene 5 pozos o más en 2016–2023, se divide la rama del pozo por la rama mediana de su área en esos años [V]:

| Rama ÷ rama típica del área (quintiles) | Sesgo de la referencia (a) | Sesgo de TabPFN (a) |
|---|---|---|
| 0,22–1,03 | +4.765 | −613 |
| 1,03–1,14 | +5.260 | +2.622 |
| 1,14–1,27 | +402 | +603 |
| 1,27–1,46 | −3.572 | +156 |
| 1,46–2,32 | **−16.055** | −3.347 |

Sesgo medio en m³. Archivo: `10_referencia_rama_relativa.csv`.

**Lectura.** La mediana por área resume pozos de 2016 a 2023, que eran más cortos. Cuando un pozo nuevo es mucho más largo que los históricos de su área, la referencia lo subestima: en el quinto con ramas más largas que la típica, en 16 mil m³. La correlación entre esa razón y el error de la referencia es −0,45 [V]. La rama relativa mediana es de 1,15 en 2024 y de 1,27 en 2025 [V]: los pozos de 2025 se alejan más de la historia de su área, y por eso la referencia empeora en ese año.

Loma Campana es el caso más claro. Tiene 79 pozos de prueba, con ramas 1,6 veces la mediana histórica del área, y la referencia los subestima en 10,2 mil m³ de promedio. TabPFN y Ridge (b) casi no muestran este patrón, porque usan la rama.

Es la explicación que la etapa 9 dejó como hipótesis 2 (§12) y es un ejemplo concreto de *distributional shift* (M2, bloque 5): la curva tipo se construye con el pasado y el diseño de los pozos cambió.

### 5.3 Los 9 pozos más largos que cualquiera del entrenamiento

Los 9 pozos con rama mayor que 4477 m son de YPF, de 2025, en Loma Campana (6) y La Amarga Chica (3), con ramas de 4487 a 4965 m (`10_pozos_rama_mayor_4477.csv`).

| Modelo | MAE en los 9 pozos (m³) | MAE en el total (m³) |
|---|---|---|
| Referencia (a) | 30.810 | 13.087 |
| Referencia (b) | 20.565 | 13.314 |
| Ridge (a) | 31.295 | 11.915 |
| Ridge (b) | 20.496 | 10.647 |
| Random Forest (b) | 22.153 | 9.996 |
| LightGBM (a) | 25.580 | 10.407 |
| TabPFN (a) | 21.748 | 10.488 |

**Lectura.** En estos pozos el error de todos los modelos se duplica. Hay tres comportamientos distintos:

- **La referencia (a)** predice lo mismo que para cualquier pozo del área, unos 34 mil m³, y subestima en 26 mil m³ de promedio.
- **Ridge (a)** extrapola la tendencia en log y sobrestima en 31 mil m³.
- **Los árboles y TabPFN** predicen casi lo mismo para todos, entre 52 y 66 mil m³ en RF (b) y entre 55 y 66 mil m³ en TabPFN (a). Es el «techo» que se vio en la etapa 7: no extrapolan, así que su error no explota, pero tampoco acompañan.

Además, los Q12 observados de estos pozos van de 14 a 92 mil m³: con la misma rama, la producción varía muchísimo. Con 9 pozos no se puede concluir mucho, pero sí se ve que **predecir pozos más largos que los conocidos es la zona de mayor riesgo del modelo** [S].

## 6. Error por operadora

![MAE y sesgo por operadora](../resultados/analisis/10_error_por_operadora.png)

| Operadora | n | Referencia (a) | Ridge (b) | RF (b) | TabPFN (a) | Sesgo TabPFN (a) |
|---|---|---|---|---|---|---|
| YPF | 374 | 12.586 | 10.147 | 9.165 | 9.120 | +1.800 |
| Vista | 88 | 13.817 | 10.883 | 10.391 | 11.551 | −608 |
| Pan American Energy | 40 | 12.355 | 10.260 | 9.892 | 11.009 | −4.543 |
| Shell | 34 | 11.935 | 10.599 | 10.094 | 11.019 | −2.135 |
| Chevron | 23 | 15.967 | 12.387 | 11.835 | 17.035 | −16.574 |
| Pampa Energía | 23 | 11.704 | 11.996 | 12.198 | 13.166 | −3.557 |
| Kilwer | 14 | 15.803 | 9.324 | 11.294 | 11.677 | −10.209 |
| Tecpetrol | 13 | 13.226 | 16.547 | 16.712 | 12.224 | +4.528 |
| Resto de operadoras | 245 | 13.854 | 11.410 | 11.265 | 12.577 | −3.744 |

MAE y sesgo en m³. Archivos: `10_error_por_operadora.csv` y `10_bootstrap_operadora.csv` [V].

**Diferencia con la referencia (a), bootstrap por PAD:**

| Modelo | YPF (80 PAD) | Resto de operadoras (73 PAD) |
|---|---|---|
| TabPFN (a) | −3.465 [−4.841; −2.234] | −1.277 [−2.389; −150] |
| Random Forest (b) | −3.420 [−4.904; −1.989] | −2.589 [−3.729; −1.473] |
| Ridge (b) | −2.439 [−4.218; −774] | −2.444 [−3.709; −1.208] |

**Lectura.** Los modelos de aprendizaje le ganan a la referencia en los dos grupos, y en los dos la diferencia es significativa. Pero en el resto de las operadoras TabPFN (a) gana por poco: 1,3 mil m³, contra 3,5 mil en YPF. Ridge (b) y RF (b) mantienen una ventaja más pareja.

En las operadoras chicas aparecen sesgos fuertes:

- **Chevron** (El Trapial Este) y **Kilwer** (Mata Mora Norte) quedan subestimadas por todos los modelos, entre 4 y 17 mil m³. Sus pozos de prueba rinden más que lo que los datos de 2016–2023 hacían esperar para su zona y su diseño.
- **Tecpetrol** queda sobrestimada.
- En Chevron, TabPFN (a) es peor que la referencia.

Es el sesgo de la operadora dominante (M2): YPF aporta el 62 % de los pozos y los modelos aprenden sobre todo su práctica. Para una operadora con pocos pozos, el modelo es menos confiable y conviene usarlo con más cautela [S].

## 7. Pozos resueltos por respaldo

En la prueba, 126 pozos caen en áreas con menos de 5 pozos en 2016–2023 y la referencia les asigna la mediana general, 33.823 m³. Son sobre todo:

- La Angostura Sur I: 41 pozos de prueba y 3 previos;
- Rincón de Aranda: 23 y 1;
- Bajada del Palo Este: 21 y 4.

Nueve pozos están en áreas sin ningún pozo previo (`10_respaldo_areas.csv`) [V].

| Grupo | n | Referencia (a) | Ridge (b) | RF (b) | TabPFN (a) |
|---|---|---|---|---|---|
| Respaldo (área con < 5 pozos) | 126 | 12.281 | 9.821 | 10.190 | 10.795 |
| Área con 5 pozos o más | 493 | 13.293 | 10.858 | 9.947 | 10.410 |
| Área sin ningún pozo previo | 9 | 26.847 | 14.444 | 16.839 | 17.633 |

MAE en m³. Archivo: `10_respaldo.csv` [V].

**Lectura.** Contra lo que suponía la etapa 9, **los pozos de respaldo no son donde la referencia falla más**: ahí su error es menor que en el resto. La mediana general está cerca del Q12 típico de esas áreas nuevas, mientras que la mediana por área de las áreas conocidas queda desactualizada por el aumento de la rama (§5.2). La ventaja de TabPFN (a) sobre la referencia en los pozos de respaldo es de −1.487 m³ [−3.429; +426], no significativa con 38 PAD. En el resto es de −2.883 [−3.947; −1.885] [V].

Los 9 pozos de áreas sin historia sí son difíciles para todos (14 a 27 mil m³), pero son muy pocos para sacar conclusiones.

## 8. Pozos que paran y pozos con mayor error

| Meses en cero en el primer año | n | Referencia (a) | Ridge (b) | RF (b) | TabPFN (a) |
|---|---|---|---|---|---|
| 0 | 590 | 13.053 | 10.399 | 9.807 | 10.343 |
| 1 o 2 | 23 | 11.149 | 11.520 | 9.873 | 9.842 |
| 3 o más | 6 | 23.884 | 31.643 | 29.075 | 27.261 |

MAE en m³. Archivo: `10_meses_cero.csv` [V].

**Lectura.** Los 6 pozos que estuvieron parados 3 meses o más en su primer año quedan sobrestimados por todos los modelos, en 24 a 32 mil m³ de promedio. Es esperable: al terminar el pozo nadie sabe que va a parar, así que ningún modelo con las entradas permitidas puede anticiparlo. Es error irreducible para este planteo.

**Los 15 pozos con mayor error de TabPFN (a)** (`10_peores_pozos.csv`) son de tres tipos:

1. **Pozos excepcionales subestimados (12 de 15).** Todos de operadoras distintas de YPF: Pan American en Lindero Atravesado, Chevron en El Trapial Este, Shell en Cruz de Lorena, Kilwer en Mata Mora Norte, Vista en Bajada del Palo Oeste. Producen entre 53 y 113 mil m³ y los modelos predicen entre 21 y 47 mil.
2. **Pozos que paran o rinden muy poco.** El pozo 166623 (YPF, Loma Campana) estuvo parado 11 de sus 12 meses (Q12 de 125 m³). El 166891 (YPF, rama de 4698 m) produjo solo 3 m³ por metro.
3. **Un posible error de datos [S].** El pozo 164941 (Vista, Bajada del Palo Oeste) declara una rama de 1116 m y un Q12 de 182.096 m³, o sea 163 m³ por metro: unas doce veces (11,7) la mediana de la población (13,9 m³/m) y el máximo de toda la tabla. Puede haber un error en la rama o en la producción declarada; no se pudo verificar con estas fuentes. **No se corrige**: las reglas de plausibilidad se fijaron en la etapa 2 y cambiarlas ahora sería una desviación del protocolo (regla especial). Queda como observación para el informe.

## 9. Importancia por permutación

**Qué es.** Se toma el modelo ya entrenado y, en los 619 pozos de prueba, se mezclan al azar los valores de una entrada entre los pozos: el pozo A recibe la arena del pozo B, y así. Si el error sube mucho, el modelo dependía de esa información; si no cambia, no la usaba. No se vio en clase con este nombre. Sirve para explicar qué hace el modelo, que es una de las exigencias de transparencia y explicabilidad del M2.

Como rama, etapas, arena y agua están muy correlacionadas (0,77 a 0,92, etapa 4), mezclar una sola deja la información disponible en las otras. Por eso también se permutan **grupos** con la misma mezcla. Se usan 10 permutaciones por entrada en Ridge y Random Forest y 5 en TabPFN, con las cinco semillas en los modelos que las tienen.

![Importancia por permutación de Ridge (b), Random Forest (a) y TabPFN (a)](../resultados/analisis/10_permutacion.png)

| Entrada o grupo | Ridge (b) | Random Forest (a) | TabPFN (a) |
|---|---|---|---|
| **Tamaño de la terminación** (rama, etapas, arena, agua) | **+3.060** | **+2.755** | **+3.106** |
| Intensidades por metro | +886 | −107 | +9 |
| Ubicación (coordenadas y área) | +245 | +173 (± 193) | +518 (± 208) |
| Operadora | +8 | −144 | −126 |
| Presión y tipo de terminación | −83 | −129 | −45 |
| Año | −2 | 0 | −15 |
| *Individualmente:* rama | +3.110 | +243 | +323 |
| *Individualmente:* área | +153 | −208 | −338 |

Aumento del MAE en m³ (positivo = la entrada importa). MAE sin permutar: Ridge (b) 10.647 y RF (a) 10.501 (entorno de Claude); TabPFN (a) 10.488 (Colab). Archivos: `10_permutacion_ridge_b.csv`, `10_permutacion_rf_a.csv` y `10_permutacion_tabpfn_a.csv` [V].

**Lectura.**

1. **Lo que más pesa es el tamaño de la terminación.** Mezclar ese grupo sube el error un 26 a 30 % en los tres modelos. En Ridge (b), casi todo lo aporta la rama, que además multiplica la predicción por metro. En Random Forest y TabPFN el peso se reparte entre agua, etapas, arena y rama (entre 220 y 830 m³ cada una): el modelo usa la que tenga a mano, y ninguna por separado es imprescindible.
2. **La ubicación aporta poco.** Unos 200 m³ en Ridge y Random Forest (en este último no se distingue de cero) y 518 m³ en TabPFN, sobre todo por la latitud (+714 m³).
3. **En Random Forest y en TabPFN, permutar el área o la operadora baja el error** (área −208 y −338 m³; operadora −144 y −126 m³). Lo que los dos modelos aprendieron de esas categorías en 2016–2023 no solo no ayuda en 2024–2025: empeora un poco la predicción. Es un indicio de sobreajuste a patrones históricos de cada área y operadora que cambiaron (M4: sobreajuste; M2: *distributional shift*) [S].
4. **El año da cero, pero eso no quiere decir que no importe.** En la prueba hay solo dos años, 2024 y 2025, los dos posteriores al entrenamiento. Los árboles los tratan igual, así que mezclarlos no cambia nada. Su efecto real (la caída de la productividad por metro) se vio en la §4.

En resumen, los modelos aprendieron sobre todo que **una terminación más grande produce más petróleo**, más un poco de ubicación. Es coherente con la falta de variables geológicas: no hay entradas que describan la roca (M4, error irreducible).

La referencia (a), el modelo elegido, no se analiza: usa solo el área, así que su importancia es trivial.

## 10. Partición aleatoria frente a temporal

**Qué se compara.** Con los 987 pozos de 2016–2023 (la prueba no participa), hay tres formas de separar 232 pozos para evaluar:

- **Temporal:** entrenar con 2016–2022 y evaluar en 2023. Es la del TFI.
- **Aleatoria por pozo:** 232 pozos al azar, como el `train_test_split` de clase (M4, Partes 2 y 3).
- **Aleatoria por PAD:** PAD enteros al azar. Evita que haya vecinos del mismo PAD a los dos lados, pero sigue mezclando años.

Las dos aleatorias se repiten 50 veces. Los hiperparámetros son los de la etapa 8 y Random Forest usa la semilla 0.

**Cómo se compara.** El MAE crudo de cada esquema no sirve para comparar, porque cada uno evalúa pozos distintos: la mezcla aleatoria incluye pozos de 2016–2018, más chicos y dispersos. Por eso se usan dos medidas comparables:

- el error **en los mismos pozos de 2023** cuando caen en la evaluación;
- la **ventaja de cada modelo sobre la referencia** dentro de la misma partición.

![Partición aleatoria frente a temporal (figura de defensa F17)](../informe/figuras/F17_particion_aleatoria_vs_temporal.png)

| Modelo | Esquema | MAE en los mismos pozos de 2023 | Ventaja sobre la referencia | R² | % que comparte PAD con el ajuste |
|---|---|---|---|---|---|
| Referencia (a) | temporal | 10.698 | — | −0,03 | 3 % |
| | aleatoria por PAD | 10.922 | — | 0,12 | 0 % |
| | aleatoria por pozo | 10.318 | — | 0,17 | 91 % |
| Ridge (a) | temporal | 11.272 | +574 | −0,17 | |
| | aleatoria por PAD | 10.120 | −2.561 | 0,41 | |
| | aleatoria por pozo | 9.813 | −2.247 | 0,41 | |
| Random Forest (a) | temporal | 9.991 | −708 | 0,17 | |
| | aleatoria por PAD | 9.241 | −3.387 | 0,48 | |
| | aleatoria por pozo | **7.796** | **−3.620** | **0,55** | |
| TabPFN (a) | temporal | 9.531 | −1.167 | 0,23 | |
| | aleatoria por PAD | 8.257 | −3.884 | 0,56 | |
| | aleatoria por pozo | **7.672** | **−4.034** | **0,59** | |

MAE y ventaja en m³. Las dos aleatorias muestran el promedio de 50 repeticiones (20 en TabPFN (a), corrido en Colab con la semilla 0). Archivos: `10_particion_resumen_todos.csv`, `10_particion_repeticiones.csv` y `10_particion_repeticiones_tabpfn.csv` [V].

**Lectura.**

1. **Sobre los mismos pozos, el error baja un 20 a 22 % con la partición aleatoria por pozo.** En Random Forest pasa de 9.991 a 7.796 m³ y en TabPFN (a), de 9.531 a 7.672. El 91 % de los pozos evaluados tiene un vecino del mismo PAD en el entrenamiento, y el bosque casi «copia» su producción.
2. **Separar por PAD saca buena parte de ese efecto, pero no todo.** El error queda en 9.241 m³: el resto del optimismo viene de mezclar años, porque el modelo «ya vio» pozos de 2023.
3. **La ventaja sobre la curva tipo se infla tres a cinco veces.** Con partición aleatoria, en todas las repeticiones, Random Forest parece ganarle a la referencia por 3,6 mil m³, TabPFN (a) por 4,0 mil y Ridge (a) por 2,2 mil. Con la partición temporal, Random Forest gana por 0,7 mil m³, TabPFN (a) por 1,2 mil y Ridge (a) pierde. En la prueba real, 2024–2025, Random Forest (a) ganó por 2,6 mil m³ (etapa 9): la partición aleatoria sobrestima esa ventaja.
4. **El R² se multiplica por dos o tres**: de 0,17 a 0,55 en Random Forest y de 0,23 a 0,59 en TabPFN (a). Es el mismo fenómeno que encontró la tesis de Fernández Gazzaniga (2026) para gas: 0,754 con partición estratificada y 0,254 con prueba desde 2023.
5. **Hasta el signo del sesgo cambia.** Random Forest sobrestima 2023 en +4,4 mil m³ con la partición temporal y subestima en −1,4 mil con la aleatoria. Con la aleatoria no se habría visto la caída de productividad de la §4.

**Conclusión para la defensa.** Si se hubiera evaluado como en clase, el informe diría que Random Forest le gana a la curva tipo por un 32 % con un R² de 0,55. Con pozos futuros la ganancia real fue del 7 % en 2023 y del 20 % en 2024–2025, con R² menores que 0,2. La partición temporal no es un detalle técnico: cambia la conclusión. Esto cumple la condición 3 de la sección 9 de la propuesta y lo que el diseño anticipó en el §5.1 [V].

## 11. P3: ¿conviene reentrenar cada año?

Para los 327 pozos de 2025 se compara cada modelo entrenado con 2016–2023 (el de la etapa 9) con el mismo modelo reentrenado con 2016–2024. Los hiperparámetros no cambian (diseño §11).

| Modelo | Sin reentrenar | Reentrenado | Diferencia | IC 95 % (bootstrap por PAD, 82 PAD) | ¿Significativa? |
|---|---|---|---|---|---|
| Referencia (a) | 14.853 | 13.590 | −1.263 | [−1.852; −757] | sí |
| Ridge (b) | 11.641 | 11.196 | −445 | [−1.114; +164] | no |
| Random Forest (a) | 11.495 | 10.808 | −687 | [−1.353; −65] | sí |
| Random Forest (b) | 10.894 | 10.651 | −243 | [−713; +217] | no |
| TabPFN (a) | 11.411 | 10.596 | −815 | [−1.517; −210] | sí |

MAE en m³; Random Forest y TabPFN con cinco semillas (TabPFN en Colab). Archivos: `10_p3.csv` y `10_p3_tabpfn.csv` [V].

**Lectura.** Reentrenar ayuda siempre, pero no por igual:

- **Referencia: es la que más gana.** Con 2024 en la base, más áreas llegan a 5 pozos: los pozos de 2025 resueltos por respaldo bajan de 97 a 55 [V], y las medianas por área suman pozos más recientes. Aun así, la referencia sigue subestimando 2025 casi lo mismo (−4.185 frente a −4.199 m³): el problema de la §5.2, la rama más larga que la histórica, no se arregla sumando un año.
- **Random Forest (a) y TabPFN (a): ganan entre 0,7 y 0,8 mil m³, de forma significativa.** El año 2024 les muestra pozos más largos y más recientes. TabPFN sigue con un sesgo chico (−1,5 mil m³).
- **Formas (b): ganan poco y no es significativo.** Ya aprovechan la rama, así que un año más de datos les agrega menos.

**Advertencia.** La P3 también es algo optimista. Para predecir un pozo de comienzos de 2025 todavía no se conocían los Q12 de los pozos de fines de 2024: es la simplificación de los 12 meses de retraso declarada en el §5.2 del diseño. Queda como limitación.

**Implicancia para la etapa 11** [S]: si el prototipo usa la referencia, conviene recalcularla cada año. El modelo final del prototipo se reentrena con 2016–2025, como ya estaba previsto.

## 12. Revisión de las hipótesis de la etapa 9

La etapa 9 (§7) propuso tres razones para que la prueba diera una ventaja significativa a los modelos de aprendizaje y la validación no. Con este análisis:

1. **Tamaño (más PAD, intervalos más angostos): se mantiene.** En 2023 las ventajas ya existían (entre −0,4 y −1,25 mil m³, etapa 9) y la prueba tiene 153 PAD frente a 63.
2. **La referencia empeora más que los modelos: se confirma y se explica.** Su error depende de cuánto más larga es la rama que la típica de su área (§5.2), y en 2025 esa diferencia crece.
3. **Más pozos por respaldo: se descarta.** En esos pozos la referencia se equivoca menos que en el resto (§7).

Hay además un factor que la etapa 9 no había nombrado: **en 2023 todos los modelos de aprendizaje sobrestimaban**, porque aprendieron la productividad del pico de 2019–2022 (§4). Al reentrenar con 2023 incluido, ese sesgo desaparece y su error baja, mientras que la referencia no tiene cómo corregir el suyo.

## 13. En qué pozos sirve el modelo y en cuáles no

![Dónde sirve el modelo y dónde no (figura de defensa F16)](../informe/figuras/F16_donde_sirve.png)

**Sirve** para los pozos que reúnen las cuatro condiciones siguientes. Son 254 de los 619 pozos de prueba; en ellos TabPFN (a) tiene un error de 8.815 m³ y el 57 % cae dentro de ±25 %, frente a 11.221 m³ y 48 % de la referencia (archivo `10_subgrupo_tipico.csv`, con los doce modelos) [V]:

- pozos de YPF;
- ramas entre 2000 y 4000 m, dentro del rango conocido;
- áreas con 5 pozos previos o más;
- pozos sin meses en cero en su primer año.

**Sirve con más cautela** para:

- **Pozos de 2025 y otros pozos muy recientes:** el error sube a 11,4 mil m³ con TabPFN (a).
- **Operadoras distintas de YPF:** la ventaja sobre la curva tipo es menor y hay sesgos fuertes en algunas, como Chevron, Kilwer y Tecpetrol.

**No sirve** para:

- **Ramas más largas que las de entrenamiento:** el error se duplica (unos 22 mil m³).
- **Pozos que van a parar:** no es anticipable con las entradas permitidas.
- **Áreas sin pozos previos.**
- **Pozos excepcionales:** el modelo los acerca al valor típico (§3), así que no sirve para identificar los mejores ni los peores.

**Frente a la curva tipo,** los modelos de aprendizaje son mejores en casi todos los grupos. La diferencia es mayor justo donde la referencia falla: ramas largas, 2025 e YPF.

## 14. Relación con la Diplomatura

| Concepto | Dónde aparece |
|---|---|
| Error irreducible (M4, Parte 1) | §3: compresión hacia el medio; §8: pozos que paran; §9: sin variables geológicas |
| Sobreajuste (M4) | §9: permutar área y operadora mejora a Random Forest; §10: la partición aleatoria lo esconde |
| Árboles y extrapolación (M4, Partes 4 y 5) | §5.3: techo de los árboles en ramas largas |
| Flexibilidad frente a rigidez (M4, Parte 1) | §4 y §5: Ridge (a) extrapola y sobrestima; la forma (b) lo corrige |
| Error de prueba como variable aleatoria (M4, Parte 3) | §6, §7 y §11: intervalos bootstrap por PAD en cada subgrupo |
| Validación y partición (M4, Partes 2 y 3) | §10: `train_test_split` aleatorio frente a partición temporal |
| *Distributional shift* (M2, bloque 5) | §4: caída de la productividad por metro; §5.2: la curva tipo queda desactualizada |
| Sesgos (M2) | §6: operadora dominante |
| Explicabilidad (M2) | §9: importancia por permutación |
| Calidad de los datos (M2, M3) | §8: posible error en la rama del pozo 164941 |

## 15. Pendientes

**Cierre de esta etapa:** revisión cruzada con OpenCode/Hy4 Flash hecha y condición para avanzar (§13) revisada con Lucila; etapa terminada el 20/11/2026.

**Para la etapa 11:**

- **Modelo del prototipo y del chatbot** (decisión con el tutor, ya anotada en la etapa 9). Este análisis agrega dos argumentos:
  - en las ramas largas y en 2025, cualquier modelo de aprendizaje es claramente mejor que la referencia;
  - ningún modelo es confiable fuera del rango de rama conocido.

  El prototipo debería **avisar cuando la rama supera 4477 m o el área no tiene pozos previos** [S].
- Si el prototipo usa la referencia, recalcularla cada año (§11).

**Para el informe:**

- presentar la comparación de particiones (§10) como argumento central de la metodología;
- declarar en las limitaciones la compresión hacia el medio (§3), el posible error del pozo 164941 (§8) y que la P3 es optimista por el retraso de 12 meses (§11).

## 16. Archivos de la etapa

- **Código:** `src/10_analisis_errores.py`, `src/10_particion_aleatoria.py`, `src/10_permutacion.py`, `src/10_p3_reentrenamiento.py` y `src/10_tablas_complementarias.py` (agregado el 20/11 tras la revisión cruzada: guarda las tablas de la §3 y de la §13, que antes no tenían archivo propio). Se corren desde `vm/`.
- **Colab:** `notebooks/10_analisis_colab.ipynb`, zip de entrada `colab/etapa10_colab.zip` y resultados `colab/resultados_etapa10.zip`; las salidas de consola quedan en `resultados/analisis/10_*_salida_colab.txt`.
- **Resultados** (`resultados/analisis/`):
  - `10_predicho_vs_observado.*` y `10_compresion_quintiles.csv`;
  - `10_subgrupo_tipico.csv` (los 254 pozos típicos de la §13);
  - `10_sesgo_por_anio.*`;
  - `10_error_por_rama.*`, `10_pozos_rama_mayor_4477.csv` y `10_referencia_rama_relativa.*`;
  - `10_error_por_operadora.*` y `10_bootstrap_operadora.csv`;
  - `10_respaldo.csv` y `10_respaldo_areas.csv`;
  - `10_meses_cero.csv` y `10_peores_pozos.csv`;
  - `10_permutacion_*.csv` (Ridge (b), Random Forest (a) y TabPFN (a)) y `10_permutacion.png`;
  - `10_particion_*` (con `_tabpfn` los de Colab y `_todos` el resumen conjunto);
  - `10_p3.csv` y `10_p3_tabpfn.csv`;
  - `10_analisis_resumen.json`.
- **Figuras de defensa:** `informe/figuras/F16_donde_sirve.png` / `.svg` y `F17_particion_aleatoria_vs_temporal.png` / `.svg`.
