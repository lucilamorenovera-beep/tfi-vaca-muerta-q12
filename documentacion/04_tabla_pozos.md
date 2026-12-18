---
title: "Etapa 4 · Tabla pozo × variables"
subtitle: "TFI · Producción de petróleo del primer año (Q12) de pozos horizontales nuevos de Vaca Muerta"
---

**Universidad Nacional de Cuyo · Facultad de Ingeniería · Diplomatura de Posgrado en Inteligencia Artificial**

**Estudiante:** Lucila Moreno · **Tutor:** Reynier Leyva La O · **Fecha:** 12 de noviembre de 2026 · **Cierre:** 13 de noviembre de 2026

> **Declaración de uso de IA generativa (consigna §8).** Este documento, el script `src/04_tabla_pozos.py`, el notebook `notebooks/04_exploracion.ipynb`, la tabla `datos/procesados/tabla_pozos.csv` y los archivos de `resultados/tabla/` y `resultados/exploracion/` fueron generados con IA generativa (Claude, Anthropic). Cada cifra sale de ejecutar el script sobre los originales congelados el 05/11/2026, con las reglas de la auditoría (etapa 2) y del diseño congelado (etapa 3). La estudiante revisó el 13/11/2026 los conteos por partición, la unión por `idpozo` y la decisión sobre el logaritmo (§8 y §11), y es responsable de su pertinencia. **Figuras y sus párrafos Lectura agregados después del cierre** (16/11/2026, generados con IA con `src/figuras_entregables/`, a pedido de la estudiante): no cambian ninguna cifra, regla ni decisión de la etapa.

**Marcas:** [V] verificado con los datos; [S] supuesto o criterio propio; [D] decisión de la estudiante.

## 1. Objetivo y resultado

La etapa 4 corresponde a la **integración y transformación** del proceso KDD (M3): juntar las dos tablas de la Secretaría de Energía en una sola, con **una fila por pozo**, sus variables de diseño (lo que se sabe al terminar el pozo) y su objetivo, Q12.

**Resultado [V]:** `datos/procesados/tabla_pozos.csv`, con **1606 filas** (una por pozo) y 34 columnas (`idpozo` y 33 variables; `04_resumen.json` informa 33 porque no cuenta `idpozo`, que en el script es el índice). Huella SHA-256: `ea6b1ec62c65bf8ab7a665bfe48e742d2ecf6482027de26c733e667b5584355f` (también en `tabla_pozos.sha256`).

| Partición | Años | Pozos | PAD aproximados |
|---|---|---:|---:|
| Entrenamiento | 2016–2022 | 755 | 245 |
| Validación | 2023 | 232 | 63 |
| Prueba | 2024–2025 (ene.–oct.) | 619 | 153 |
| **Total** | | **1606** | **450** |

La suma de PAD por partición (461) supera el total (450) porque 10 PAD tienen pozos de más de una partición (§5.2). Por la misma razón, la suma de PAD por año de la §6.1 da 481: un PAD con pozos de varios años se cuenta en cada año. Los 20 de diferencia con 461 son PAD con pozos de distintos años dentro de entrenamiento o de prueba.

**Protección de la prueba.** La tabla trae Q12 de los 1606 pozos, porque el diseño pide construirla completa (§10 del diseño congelado). Pero ni el script ni el notebook imprimen, resumen o grafican Q12 de 2024–2025: de la prueba solo se informan cantidades de pozos y de PAD. El notebook filtra 2016–2023 en una línea y lo comprueba con `assert`. **Recomendación:** no abrir `tabla_pozos.csv` con Excel (además de alterar el formato, mostraría los Q12 de la prueba).

## 2. Cómo se reconstruye la población

El script no confía en una lista copiada: vuelve a aplicar las reglas desde los originales y **comprueba pozo por pozo** que el resultado coincide con la auditoría (`resultados/auditoria/02_pozos_auditoria.csv`). Si algo no coincide, se detiene. Se verifica [V]:

- los mismos 1606 `idpozo`, con el mismo año de primera producción, operadora, área y partición;
- la misma cantidad de registros de fractura por pozo;
- las mismas marcas de plausibilidad (R-P3 a R-P7) y las mismas banderas (`mes_faltante_imputable` de la auditoría, que en la tabla se llama `mes_faltante_imputado`; `arranque_irregular`; `frac_mas_24m_antes`).

## 3. Q12: de las filas de producción a un número por pozo

La tabla de producción tiene **una fila por pozo y por mes**, con el petróleo del mes en m³ (`prod_pet`). Q12 resume los primeros 12 meses en un solo número (diseño, §3.1):

1. **Primer mes** = primer mes con `prod_pet > 0` (R-D1).
2. **Ventana** = ese mes y los 11 siguientes, en meses calendario.
3. **Q12** = suma del petróleo de los 12 meses. Un mes en cero cuenta y suma 0 (R-D7); un negativo se tomaría como 0 (R-D8; no hay ninguno [V]).
4. **Mes sin declarar** (R-D6): si falta **una** fila en la ventana, se completa con el promedio del mes anterior y del siguiente. El siguiente puede ser el mes 13 si el que falta es el 12. Si no hay mes siguiente publicado, se usa solo el anterior. Con dos o más faltantes el pozo se excluiría (no hay ninguno [V]).

**Imputaciones [V]:** 31 pozos (1 de entrenamiento, 14 de validación y 16 de prueba). En 30 falta 2024-09, el mes que Shell no declaró; en 1 falta 2019-03. Todos quedan marcados en `mes_faltante_imputado` y el mes imputado figura en `mes_imputado`.

**Q12 por metro** (`q12_por_m`) = Q12 / rama. Es el objetivo de la forma (b) del diseño (P2).

## 4. La unión entre producción y fractura

Esta es una de las dos cosas que el plan pide poder explicar en la defensa. La idea es simple: cada pozo tiene un identificador numérico, `idpozo`, que aparece en las dos tablas. La unión es un `join` por `idpozo` (M4, Parte 2), pero antes hay que dejar **un solo registro de fractura por pozo**, para que la unión sea uno a uno y ningún pozo aparezca duplicado.

### 4.1 Paso a paso

1. **Fractura de Vaca Muerta:** se filtran los registros con `formacion_productiva == "vaca muerta"`.
2. **Duplicados exactos → uno** (R-F1) y **misma fecha de inicio → la carga más reciente** (R-F2).
3. **Fechas** (R-F3): solo sirven para ubicar la fractura en el tiempo. Se ignoran las posteriores al 30/10/2026 (última carga).
4. **Refracturas** (R-F4): un registro que empieza más de 1 mes después del primer mes con petróleo es una intervención posterior y se descarta. Usarlo sería fuga de información (diseño, §4.2). En la población hay **4 pozos con una refractura descartada [V]**.
5. **Varios registros previos** (R-F5): se sumarían como una sola terminación. En la población final ningún pozo tiene más de un registro previo [V], así que la regla queda escrita pero no se aplica.
6. **Unión por `idpozo`** con la población de producción. El script comprueba que los 1606 pozos encuentran su fractura y que no hay filas repetidas.

**Por qué `idpozo` y no `sigla`.** La sigla es el nombre de la **perforación**, el agujero (por ejemplo `VIS.Nq.BPO-2391(h)`). El `idpozo` identifica esa perforación **produciendo de una formación**. Un agujero que produce de dos formaciones tiene una sigla y dos `idpozo`. En la etapa 1 se encontró que 167 siglas corresponden a más de un `idpozo`; en esta etapa se revisaron una por una [V]:

- abarcan 352 `idpozo` (149 siglas con 2 y 18 con 3); ningún `idpozo` tiene más de una sigla;
- en **166 de 167** los `idpozo` son de formaciones distintas (por ejemplo Quintuco y Vaca Muerta) y en 163 tienen las mismas coordenadas de boca de pozo. Es el mismo agujero, casi siempre un pozo **vertical** que atraviesa varias capas y produce de más de una;
- 5 casos raros (una sigla con dos `idpozo` en la misma formación, dos siglas con `idpozo` a más de 1 km, traspasos de operadora) quedan todos fuera de la población.

Que el `idpozo` corresponde a la combinación de pozo y formación es una interpretación a partir de los datos (coordenadas iguales, formaciones distintas); no se encontró escrita en la documentación de la Secretaría [S].

Un pozo horizontal corre dentro de una sola capa, así que en la población la sigla y el `idpozo` van casi siempre uno a uno. **La excepción es un pozo** de entrenamiento, `YPF.Nq.LajE.x-1` (`idpozo` 160930), que primero fue un pozo vertical de Lajas (`idpozo` 147635, fracturado en 2014, rama 0 m) y en 2019 se usó para producir de Vaca Muerta (rama 1873 m). Una unión por sigla le habría pegado la fractura de Lajas o lo habría duplicado. Con `idpozo` recibe solo su fractura de Vaca Muerta, y Q12 solo suma producción de Vaca Muerta.

![Unión de producción y fractura por idpozo](../informe/figuras/F02_union_produccion_fractura.png)

**Lectura [V].** La figura arma la fila del pozo 161998. De producción entran los 12 meses desde 2021-02: 2021-01 vale 0 y 2022-02 queda fuera de la ventana. Q12 = 56.206 m³. De fractura entra solo el registro de 10/12/2020 (2708 m, 56 etapas, 13.604 t). La refractura de 24/01/2026 se descarta (R-F4). La unión por `idpozo` da una sola fila, con las cifras verificadas a mano en la §7.1.

### 4.2 Plausibilidad

Después de la unión se aplican las reglas R-P3 a R-P7 de la auditoría: el valor fuera de rango pasa a **faltante**, sin excluir el pozo. En la tabla quedan faltantes [V]: etapas 2, arena 3, agua 3 y presión 3 (de 1606). El pipeline los imputará con la mediana del entrenamiento (etapa 6). La potencia (151 faltantes) **no está en la tabla**, porque el diseño la excluye como variable de entrada (§4.2).

### 4.3 Términos de dominio

- **Rama horizontal (m):** el tramo del pozo que corre horizontal dentro de la roca. Más rama significa más roca en contacto con el pozo.
- **Etapas de fractura:** la rama se fractura por tramos. Cada etapa es una inyección de agua y arena a presión que abre fisuras en la roca.
- **Arena (agente de sostén):** se bombea con el agua y queda dentro de las fisuras para que no se cierren cuando baja la presión.
- **Tipo de terminación:** la técnica para aislar y fracturar cada etapa (tapón y disparo, punzado, camisas deslizables).

## 5. Intensidades y PAD

### 5.1 Intensidades por metro de rama

| Columna | Cálculo |
|---|---|
| `etapas_por_1000m` | etapas / rama × 1000 |
| `arena_t_m` | arena total (t) / rama |
| `agua_m3_m` | agua (m³) / rama |

Se calculan con los valores **después** de la plausibilidad: si el valor de base es faltante, la intensidad también (diseño, §4.1).

### 5.2 PAD aproximado

Un **PAD** es la locación en superficie desde la que se perforan varios pozos uno al lado del otro. Los datos no lo traen, así que se aproxima con las coordenadas de la boca del pozo (diseño, §8.2): dos pozos a **menos de 50 m** (distancia haversine) van al mismo PAD, y la relación se encadena (enlace simple). Se calcula con `BallTree` de scikit-learn y componentes conexas de SciPy.

**Resultado [V]:** 450 PAD sobre 1606 pozos.

| Pozos en el PAD | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Cantidad de PAD | 44 | 85 | 57 | 172 | 31 | 54 | 4 | 1 | 2 |

El caso típico es un PAD de 4 pozos. Los PAD de 7 a 9 pozos pueden ser dos locaciones vecinas unidas por el encadenamiento; según el diseño, eso solo ensancha un poco los intervalos (§8.2).

![Tamaño de los PAD aproximados](../resultados/tabla/04_pozos_por_pad.png)

**Lectura [V].** El tamaño más frecuente es 4 pozos: 172 de los 450 PAD (38 %), con 688 pozos. Hay 44 PAD de un solo pozo y solo 7 de 7 a 9 pozos, que pueden ser locaciones vecinas unidas por el encadenamiento. En promedio hay 3,6 pozos por PAD (1606 / 450).

**Hallazgo útil para la defensa [V].** Solo **10 PAD** tienen pozos de más de una partición (57 pozos). Apenas **6 pozos de validación** comparten PAD con pozos de entrenamiento, y **22 de prueba** lo comparten con entrenamiento o validación. Con la partición por año, casi todos los PAD quedan enteros de un solo lado. Con una partición aleatoria, en cambio, los pozos de un mismo PAD caerían a los dos lados, y el modelo podría «copiar» la respuesta del vecino. Esto se mide en la etapa 10.

![Mapa de pozos por partición](../informe/figuras/F07_mapa_pozos_por_particion.png)

**Lectura [V].** Las tres particiones ocupan la misma zona general de la cuenca, pero no los mismos lugares: cada año se suman PAD nuevos, y algunos sectores tienen muchos más pozos en prueba que en entrenamiento. Es otra cara del *distributional shift* (M2): además del diseño, cambia la ubicación de los pozos.

## 6. Conteos y reconciliación con la propuesta

### 6.1 Por año [V]

| Año | Partición | Pozos | PAD | Operadoras | Áreas | Mes imputado | Arranque irregular |
|---|---|---:|---:|---:|---:|---:|---:|
| 2016 | entrenamiento | 64 | 31 | 3 | 6 | 0 | 0 |
| 2017 | entrenamiento | 59 | 26 | 6 | 11 | 0 | 0 |
| 2018 | entrenamiento | 82 | 38 | 6 | 12 | 1 | 0 |
| 2019 | entrenamiento | 108 | 43 | 8 | 21 | 0 | 6 |
| 2020 | entrenamiento | 71 | 23 | 6 | 13 | 0 | 0 |
| 2021 | entrenamiento | 171 | 45 | 6 | 12 | 0 | 0 |
| 2022 | entrenamiento | 200 | 57 | 7 | 19 | 0 | 2 |
| 2023 | validación | 232 | 63 | 11 | 23 | 14 | 1 |
| 2024 | prueba | 292 | 73 | 11 | 23 | 16 | 2 |
| 2025 (ene.–oct.) | prueba | 327 | 82 | 9 | 23 | 0 | 1 |

### 6.2 De 1550 a 1606 pozos [V]

Para comparar pozo por pozo, el script reconstruye el conjunto preliminar del 05/11 con sus criterios: 12 meses **con fila** desde el primer mes con petróleo, tipo de pozo = el del **último** mes publicado, fractura = el **último** registro del pozo y rama > 0. La reconstrucción da exactamente **1550 pozos (734 / 217 / 599)**, igual que la propuesta.

| | Pozos |
|---|---:|
| En los dos conjuntos | 1542 |
| **Solo en el TFI** | **64** |
| – un mes sin declarar: la propuesta exigía 12 filas y el TFI lo imputa (R-D6) | 31 |
| – tipo de pozo: la propuesta usaba el último mes (que a veces es «Otro tipo» o «Gasífero»); el TFI usa el del primer mes con petróleo (R-D2) | 33 |
| **Solo en la propuesta** | **8** |
| – no petrolíferos según el primer mes con petróleo (R-D2) | 4 |
| – la única fractura es posterior a la producción (R-F4) | 2 |
| – rama menor que 500 m (R-P1) | 2 |

1550 + 64 − 8 = 1606. Ningún pozo que está en los dos conjuntos cambia de año. El detalle está en `resultados/tabla/04_reconciliacion_1550.csv`. Las diferencias son las esperadas de las reglas de la auditoría y no cambian ninguna decisión.

![Conciliación de 1550 a 1606 pozos](../informe/figuras/F10_conciliacion_1550_1606.png)

**Lectura [V].** De los 1550 pozos de la propuesta, 8 quedan fuera por reglas de la auditoría (4 no petrolíferos, 2 con fractura posterior y 2 con rama menor que 500 m) y quedan 1542 en común. Se suman 33 pozos por tomar el tipo de pozo del primer mes con petróleo (R-D2) y 31 por imputar un mes sin declarar (R-D6), y se llega a 1606. Ningún pozo común cambia de año.

## 7. Verificación manual de dos pozos

Los dos pozos se eligieron con una regla fija, solo de entrenamiento y validación: (a) el pozo de entrenamiento de menor `idpozo` con una refractura descartada, para comprobar que la unión toma el registro correcto; (b) el pozo de validación de menor `idpozo` con un mes imputado. Los datos mes a mes están en `resultados/tabla/04_verificacion_produccion.csv` y los registros de fractura, en `04_verificacion_fractura_pozo_<idpozo>.csv`.

### 7.1 Pozo 161998 · `VIS.Nq.BPO-2391(h)` · VISTA · Bajada del Palo Oeste · entrenamiento

- **Primer mes:** 2021-01 tiene `prod_pet` = 0, así que el primer mes con petróleo es **2021-02**. La ventana va de 2021-02 a 2022-01.
- **Suma de los 12 meses** (m³): 926,9 + 7651,2 + 9412,6 + 7975,5 + 6268,0 + 6335,1 + 4088,7 + 1824,1 + 2825,0 + 2832,1 + 3012,7 + 3054,5 = **56.206,19**. En la tabla: `q12_m3` = 56.206,19 ✓.
- **Fractura:** el pozo tiene dos registros. El de 10/12/2020 a 08/01/2021 (2708,3 m de rama, 56 etapas, 13.604,5 t de arena) es anterior a la producción. El de 24/01/2026 es una refractura, cinco años después, y se descarta (R-F4). En la tabla: rama 2708,3, etapas 56, arena 13.604,49 ✓, `refractura_descartada` = True.
- **Intensidades:** 13.604,49 / 2708,3 = 5,02 t/m; 56 / 2708,3 × 1000 = 20,7 etapas cada 1000 m; Q12 por metro = 56.206,19 / 2708,3 = 20,75 m³/m ✓.

### 7.2 Pozo 164010 · `SHE.Nq.CdL-58(h)` · Shell · Cruz de Lorena · validación

- **Primer mes:** 2023-10 (2023-09 vale 0). La ventana va de 2023-10 a 2024-09.
- **Mes faltante:** no hay fila de 2024-09, que es el mes 12. Se imputa con el promedio de 2024-08 (4606,39) y 2024-10 (4193,77, el mes 13): **4400,08 m³**.
- **Suma:** 11 meses declarados (39.227,40) + 4400,08 = **43.627,48**. En la tabla: `q12_m3` = 43.627,48 ✓, `mes_faltante_imputado` = True.
- **Fractura:** un solo registro (19/07/2022 a 06/08/2022; 3275 m, 55 etapas, 13.289 t, Punzado), 15 meses antes de la producción ✓.

![Línea de tiempo de los dos pozos verificados](../informe/figuras/F04_linea_tiempo_de_un_pozo.png)

## 8. Exploración 2016–2023: deriva tecnológica

Medianas por año de primera producción (notebook `04_exploracion.ipynb`; tabla en `resultados/exploracion/04_medianas_por_anio_2016_2023.csv`) [V]:

| Año | Pozos | Q12 (m³) | Rama (m) | Etapas | Arena (t) | Q12/m (m³/m) | Arena (t/m) | Etapas/1000 m |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2016 | 64 | 17.674 | 1411 | 18 | 4260 | 13,2 | 3,0 | 12,7 |
| 2017 | 59 | 17.738 | 1476 | 19 | 3901 | 11,8 | 2,5 | 12,7 |
| 2018 | 82 | 27.118 | 2000 | 25,5 | 5914 | 13,2 | 2,9 | 12,7 |
| 2019 | 108 | 33.270 | 2218 | 32 | 7701 | 16,0 | 3,6 | 14,0 |
| 2020 | 71 | 34.496 | 2207 | 34 | 7797 | 16,6 | 3,8 | 15,7 |
| 2021 | 171 | 38.317 | 2536 | 37 | 8249 | 15,8 | 3,5 | 15,2 |
| 2022 | 200 | 39.626 | 2581 | 40 | 9308 | 15,3 | 3,6 | 15,5 |
| 2023 (val.) | 232 | 37.181 | 2700 | 44 | 10.191 | 14,4 | 3,8 | 16,5 |

![Medianas por año, 2016–2023](../resultados/exploracion/04_medianas_por_anio_2016_2023.png)

**Lectura [V].** Las medianas son las de la tabla anterior. La rama pasa de 1411 a 2700 m y la arena de 4260 a 10.191 t. Q12 sube de 17.674 a 39.626 m³ hasta 2022 y baja a 37.181 m³ en 2023. Q12 por metro, en cambio, se mueve en una franja estrecha (11,8 a 16,6 m³/m), con su máximo en 2020. La banda muestra el rango intercuartil: la dispersión entre pozos de un mismo año es grande frente al cambio de la mediana.

**Observación sobre la deriva tecnológica.**

- **El diseño cambia todos los años.** De 2016 a 2023 la rama mediana casi se duplica (×1,9) y las etapas y la arena más que se duplican (×2,4). También aumenta la intensidad: más arena y más etapas por metro (×1,3).
- **Q12 crece con el diseño hasta 2022** (×2,2) y en 2023 baja un poco, aunque la rama siga creciendo.
- **Q12 por metro cambia mucho menos** (×1,09 entre 2016 y 2023). Sube hasta 2020 y desde ahí baja (de 16,6 a 14,4 m³/m). La mayor parte del aumento de Q12 viene de pozos más largos, y en los últimos años cada metro adicional rinde algo menos.

**Qué implica para el modelo.** Es un *distributional shift* (M2): cada cohorte nueva trae diseños que el entrenamiento casi no vio, y por eso la partición es por año. Para los árboles, que no extrapolan (M4, Parte 4), la forma (b) es la respuesta del diseño a las ramas largas (P2). Pero la caída de Q12 por metro desde 2020 indica que la forma (b) tampoco es automática: si la tendencia sigue, multiplicar por ramas más largas podría sobrestimar. Se decide con evidencia en la validación (etapa 8), no acá.

![Rama por año y pozos por encima de 3143 m](../informe/figuras/F09_rama_por_particion.png)

**Lectura [V].** Solo con variables de diseño (sin mirar Q12 de la prueba): el 5,0 % de los pozos de entrenamiento supera los 3143 m de rama, frente al 15,5 % de validación y el 36,7 % de prueba. Es la extrapolación que plantea P2.

![Q12 frente a rama, 2016–2023](../resultados/exploracion/04_q12_vs_rama.png)

**Lectura [V].** Q12 crece con la rama (correlación de Spearman 0,57), pero con mucha dispersión: a igual rama, Q12 varía varias veces. Q12 por metro, en cambio, no muestra relación con la rama (Spearman ≈ 0): su mediana se mantiene entre 13 y 16 m³/m en todos los tramos. Es la observación que sostiene la forma (b) del objetivo: si el rendimiento por metro no depende del largo, multiplicar por la rama es una forma razonable de extrapolar [S: se comprueba en la etapa 8].

**Observación sobre el logaritmo (no cambia el diseño).** En 2016–2023, Q12 en m³ es apenas asimétrico a la derecha (asimetría 0,7; el percentil 99 es 2,2 veces la mediana) [V]. El diseño (§3.2) suponía pocos pozos muy productivos; lo que aparece en cambio es que **log(Q12) tiene una cola larga a la izquierda** (asimetría −2,2), formada por pocos pozos de producción muy baja (el 1 % produce menos de 4705 m³; el mínimo es 93 m³).

En logaritmo, el pozo mínimo queda a 5,9 unidades de la mediana y el máximo a 1,3. Como Ridge minimiza errores al cuadrado, los pozos lejanos pesan mucho: **los 10 pozos más bajos (1 %) aportan el 28 % de la variación total de log(Q12), frente al 4 % en m³** [V]. Son estos:

| idpozo | Año | Operadora | Rama (m) | Q12 (m³) | Meses en cero |
|---|---|---|---:|---:|---:|
| 160696 | 2019 | YPF | 1744 | 93 | 9 |
| 160848 | 2019 | YPF | 1984 | 508 | 10 |
| 160697 | 2019 | YPF | 1952 | 2141 | 8 |
| 160557 | 2019 | Shell | 1970 | 2165 | 5 |
| 160473 | 2019 | Shell | 1500 | 2733 | 4 |
| 160754 | 2019 | Shell | 1948 | 2816 | 6 |
| 160752 | 2019 | Shell | 1500 | 3060 | 7 |
| 159805 | 2018 | Pan American Energy | 2000 | 3188 | 0 |
| 157733 | 2017 | Wintershall | 1000 | 3956 | 1 |
| 158177 | 2017 | Wintershall | 1000 | 4557 | 1 |

Siete de los diez estuvieron parados entre 4 y 10 de sus primeros 12 meses, todos en 2019. Su Q12 bajo no se explica por la roca ni por el diseño de la fractura, y ninguna variable de entrada puede anticiparlo: en términos de M4 es, en gran parte, error irreducible. Están en la tabla porque la auditoría decidió no excluir pozos por su producción (R-D7), para no seleccionar según el resultado.

**Decisión de la estudiante (13/11/2026) [D]:** el diseño congelado no se modifica. Todavía no hay evidencia de que sea un problema para el modelo, solo para la distribución, y cambiar el objetivo después de mirar los datos es lo que el congelamiento busca evitar. Se revisa en la etapa 6 (residuos de Ridge, `alpha` elegido en los pliegues internos de 2021 y 2022, MAE con y sin `arranque_irregular`) y en el análisis de errores (etapa 10). Si aparece un problema real, se propone el cambio con el aviso de cambio en una etapa terminada; como la prueba sigue cerrada, no sería una desviación del protocolo. La métrica de evaluación (MAE en m³) no se ve afectada: en m³ estos pozos pesan como cualquier otro.

![Distribución de log10(Q12), entrenamiento y validación](../resultados/exploracion/04_distribucion_q12_2016_2023.png)

**Lectura [V].** En escala logarítmica, entrenamiento y validación se concentran en el mismo rango, alrededor de log10(Q12) ≈ 4,5 (unos 30.000 m³). La validación es más concentrada. La cola izquierda es casi toda de entrenamiento: el mínimo es 93 m³ (log10 ≈ 2,0) y los 10 pozos más bajos son de 2017 a 2019 (tabla anterior). Es la asimetría negativa de log(Q12) descrita arriba.

**Correlación entre las entradas.**

![Correlación entre las entradas numéricas, entrenamiento](../resultados/exploracion/04_correlacion_entradas.png)

**Lectura [V].** Rama, etapas, arena y agua están muy correlacionadas entre sí (de 0,77 a 0,92) y también con el año (de 0,62 a 0,67): los pozos más nuevos son más largos y llevan más de todo. Para Ridge es un caso de colinealidad, donde la regularización estabiliza los coeficientes; por eso esos coeficientes no deben leerse uno por uno como «efecto» de cada variable (etapa 6). Longitud y latitud tienen correlación −0,74 porque el desarrollo se extiende en una franja de noroeste a sureste. Se calculó solo con entrenamiento.

## 9. Columnas de la tabla

| Columna | Contenido | ¿Entrada del modelo? |
|---|---|---|
| `idpozo` | identificador del pozo (clave de la unión) | no |
| `sigla` | nombre del pozo | no |
| `operadora`, `area` | del primer mes con petróleo, nombres unificados (R-D3) | sí (categóricas) |
| `primer_mes`, `anio_primera_produccion` | primer mes con petróleo (AAAA-MM) y su año | el año, sí |
| `particion` | entrenamiento / validacion / prueba | no (define la partición) |
| `pad`, `pozos_en_pad` | PAD aproximado y su tamaño | no (solo bootstrap) |
| `x_lon`, `y_lat` | longitud y latitud de la boca del pozo (grados) | sí |
| `tipo_terminacion` | técnica de terminación | sí (categórica) |
| `rama_m`, `etapas`, `arena_t`, `agua_m3`, `presion_psi` | diseño de la fractura; fuera de rango → vacío | sí |
| `etapas_por_1000m`, `arena_t_m`, `agua_m3_m` | intensidades por metro de rama | sí |
| `q12_m3` | objetivo, forma (a) | objetivo |
| `q12_por_m` | objetivo, forma (b) | objetivo |
| `n_registros_fractura`, `refractura_descartada`, `meses_fractura_a_produccion` | trazabilidad de la unión | no |
| `mes_faltante_imputado`, `mes_imputado`, `meses_cero`, `arranque_irregular`, `frac_mas_24m_antes` | banderas de la auditoría | no (solo análisis de errores) |
| `etapas_marcado`, `arena_t_marcado`, `agua_m3_marcado`, `presion_psi_marcado` | si el valor original se pasó a vacío | no |

Las columnas marcadas «no» están para trazabilidad y análisis. Usarlas como entradas sería fuga de información o redundancia (diseño, §4.2). El pipeline de la etapa 6 tiene que seleccionar las entradas por nombre.

## 10. Relación con la Diplomatura

- **M3 (KDD y ETL):** integración de dos fuentes por una clave y transformación (Q12, intensidades). Es el paso de *datos* (filas mensuales) a *información* (un resumen por pozo).
- **M4, Parte 2 (Pandas):** `read_csv` con codificación, `groupby`, `join` y comprobaciones con `assert` en lugar de eliminaciones automáticas.
- **M2 (calidad de datos y *distributional shift*):** la imputación del mes de Shell evita sacar a una operadora de validación; la deriva por año justifica la partición temporal.
- **M7 (reglas de oro):** no se trabaja sobre los originales (se verifican sus huellas) y los resultados se comprueban a mano (§7).

## 11. Condición para avanzar

> «Sabes cuántos pozos hay en cada partición y qué fila corresponde a cada pozo.»

- Pozos por partición: 755 / 232 / 619 (§1); PAD: 245 / 63 / 153.
- Una fila por `idpozo`, con la unión y Q12 verificados a mano en dos pozos (§7) y la coincidencia con la auditoría comprobada por el script (§2).

**Revisión con la estudiante (13/11/2026):** explicó con sus palabras que hay 755 pozos de entrenamiento, 232 de validación y 619 de prueba (en 245, 63 y 153 PAD, con 3 o 4 pozos por PAD), que cada fila es un pozo identificado por su `idpozo` y que la unión no se hace por sigla porque la sigla se repite: nombra la perforación, y una perforación que produce de varias formaciones tiene varios `idpozo`. **Condición cumplida. Etapa 4 cerrada el 13/11/2026.**

## 12. Pendientes para las etapas siguientes

- **Etapa 5:** la referencia usa `area` tal como está en la tabla (nombres sin espacios sobrantes) y el respaldo con menos de 5 pozos de entrenamiento (diseño, §6.1).
- **Etapa 6:** seleccionar las entradas por nombre (§9); revisar los residuos de Ridge en log(Q12) por la cola izquierda y los 10 pozos de producción muy baja (§8); informar el MAE con y sin `arranque_irregular`.
- **Etapa 8:** tener en cuenta la caída de Q12 por metro desde 2020 al interpretar la forma (b).
- **Etapa 10:** usar el hallazgo de los PAD (§5.2) en la comparación con la partición aleatoria.

## 13. Archivos de la etapa

```text
vm/
  src/04_tabla_pozos.py                         construcción de la tabla (ejecutar desde vm/)
  datos/procesados/tabla_pozos.csv              1606 pozos × 34 columnas (idpozo + 33)
  datos/procesados/tabla_pozos.sha256           huella de la tabla
  notebooks/04_exploracion.ipynb                exploración 2016–2023
  resultados/tabla/04_resumen.json              cifras de este documento
  resultados/tabla/04_conteos_por_anio.csv
  resultados/tabla/04_reconciliacion_1550.csv
  resultados/tabla/04_verificacion_produccion.csv
  resultados/tabla/04_verificacion_fractura_pozo_161998.csv
  resultados/tabla/04_verificacion_fractura_pozo_164010.csv
  resultados/exploracion/04_medianas_por_anio_2016_2023.csv / .png
  resultados/exploracion/04_distribucion_q12_2016_2023.png
  resultados/tabla/04_pozos_por_pad.png         figuras agregadas el 16/11/2026
  resultados/exploracion/04_q12_vs_rama.png        (src/figuras_entregables/)
  resultados/exploracion/04_correlacion_entradas.png
  informe/figuras/F02, F04, F07, F09, F10        figuras compartidas con la defensa
```
