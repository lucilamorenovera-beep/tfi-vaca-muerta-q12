---
title: "Etapa 2 · Auditoría de calidad de datos y reglas de limpieza"
subtitle: "TFI · Producción de petróleo del primer año (Q12) de pozos horizontales nuevos de Vaca Muerta"
---

**Universidad Nacional de Cuyo · Facultad de Ingeniería · Diplomatura de Posgrado en Inteligencia Artificial**

**Estudiante:** Lucila Moreno · **Tutor:** Reynier Leyva La O · **Fecha:** 9 de noviembre de 2026

> **Declaración de uso de IA generativa (consigna §8).** Este documento, el script `src/02_auditoria.py`, el notebook `notebooks/02_auditoria.ipynb` y las tablas de `resultados/auditoria/` fueron generados con IA generativa (Claude, Anthropic). Cada cifra sale de ejecutar el script sobre los originales congelados el 05/11/2026. La estudiante autorizó el reemplazo de `fractura.csv` (§2), revisa las reglas y es responsable de su pertinencia. **Figuras agregadas el 16/11/2026** (generadas con IA con `src/figuras_entregables/`, a pedido de la estudiante): no cambian ninguna cifra, regla ni decisión de la etapa.

**Marcas:** [V] verificado con los datos; [S] supuesto o criterio propio, sin documentación oficial.

## 1. Objetivo y alcance

La etapa 2 corresponde a la **limpieza y el preprocesamiento** del proceso KDD (M3): conocer los problemas de calidad de los datos y escribir, **antes de modelar**, una regla para cada uno. Como dice el resumen del módulo, limpiar no significa siempre eliminar: según el caso, una regla puede excluir un pozo, marcar un valor como faltante, corregir o agregar registros, o solo dejar constancia del problema. Cada exclusión es una regla con nombre (R-…) y su conteo, no un `dropna()` automático (M4, Parte 2).

La calidad de los datos importa doblemente. Afecta la precisión del modelo, y una limpieza desigual puede introducir sesgos (M2): por ejemplo, si se descartaran sobre todo los pozos de una operadora.

**Protección de la prueba.** La auditoría **no calcula Q12 ni ningún resumen de producción**, tampoco en entrenamiento: eso corresponde a la etapa 4. De la producción solo usa (a) la fecha del primer mes con petróleo y (b) cuántos meses de la ventana de 12 están presentes, faltan o valen cero. Las variables de diseño (rama, etapas, arena, etc.) se revisan en todos los años, porque son entradas que se conocen al terminar el pozo.

## 2. Integridad de los originales

Antes de leer los archivos, el script compara sus huellas SHA-256 con `SHA256SUMS.txt` y se detiene si no coinciden.

**Incidente detectado y corregido [V].** Al empezar la etapa, `vm/datos/originales/fractura.csv` no coincidía con su huella. Después del cierre de la etapa 1, el archivo se había abierto y guardado con Excel, que con la configuración regional argentina:

- cambió el separador a `;`;
- pasó las fechas a `20/4/2019`;
- tomó los puntos decimales como separadores de miles: por ejemplo, `3903.705` t pasó a `3.903.705`.

Es el error de **conversión de formatos** que describe M3 (fechas, separadores decimales), y por eso M7 recomienda no trabajar nunca sobre los originales. Con la autorización de Lucila, el archivo se reemplazó por la copia intacta de `vaca-muerta-initial-production/datos/fractura.csv`. Hoy las dos huellas coinciden con las registradas el 05/11/2026 [V]. **Regla de trabajo:** los CSV de `originales/` no se abren con Excel; si hace falta verlos, se usa una copia.

## 3. Selección: Vaca Muerta en las dos tablas [V]

| | Producción (`noconv.csv`) | Fractura (`fractura.csv`) |
|---|---|---|
| Filtro | `formacion == "vaca muerta"` | `formacion_productiva == "vaca muerta"` |
| Filas / pozos | 223.327 / 3453 | 3146 / 3132 |
| Cuenca | toda Neuquina | toda Neuquina |
| Duplicados | ninguna fila pozo-mes repetida | 14 pozos con más de un registro (28 filas) |
| Cambios dentro del pozo | formación, área y coordenadas nunca cambian; `tipopozo` cambia en 659 pozos y `empresa` en 296 | — |

- **Coherencia entre tablas:** ningún pozo produce en Vaca Muerta y tiene la fractura cargada en otra formación, ni al revés [V]. La unión se hace por `idpozo` (regla de la etapa 1: `sigla` no es única).
- **Subtipo de recurso:** 3 pozos de Vaca Muerta figuran como TIGHT y 2 sin dato. No se usa como filtro, porque Vaca Muerta es *shale* y la formación ya identifica la población [S].

## 4. Problemas y reglas

### 4.1 Tabla de producción

| Regla | Problema [V] | Decisión | Efecto |
|---|---|---|---|
| **R-D1** Primer mes | No hay fecha de terminación en la tabla | El primer mes con producción es el primer mes con `prod_pet > 0`. Q12 se cuenta desde ese mes | 3193 pozos de Vaca Muerta con petróleo |
| **R-D2** Tipo de pozo | `tipopozo` cambia entre meses. En la mayoría de los casos alterna entre «Otro tipo» y Petrolífero o Gasífero, y aparece «Otro tipo» en meses parados | Manda el tipo del primer mes con petróleo. Si es «Otro tipo» o falta, se usa el más frecuente en la ventana de 12 meses, sin contar «Otro tipo» | 5 pozos resueltos por frecuencia. El tipo del primer mes coincide con el más frecuente salvo en 10 pozos |
| **R-D3** Operadora y área | `empresa` cambia en 296 pozos; la misma compañía aparece con varios nombres | Mandan la operadora y el área del primer mes con petróleo. Los nombres se unifican por raíz: VISTA (3 grafías), PAN AMERICAN ENERGY, WINTERSHALL, GEOPARK y PLUSPETROL (2 cada una) [S] | En la población, solo 11 pozos cambian de operadora dentro de sus 12 meses |
| **R-D4** Cohortes | Hay pozos de 2006 a 2026 | Primera producción entre 2016 y 2025 (antes de 2016 es otra población, ver §6) | — |
| **R-D5** Ventana completa | Los datos llegan hasta 2026-09 | Los 12 meses tienen que caer dentro de los datos: primer mes hasta **2025-10**. La cohorte 2025 incluye solo los pozos con primera producción entre enero y octubre | 53 pozos excluidos (los de nov. 2025 a 2026) |
| **R-D6** Mes sin declarar | **Hallazgo nuevo:** Shell no declaró septiembre de 2024. Sus 150 pozos de Vaca Muerta aparecen en agosto y octubre, pero no en septiembre. Hay otro mes faltante aislado (2019-03) | Si falta **un** mes dentro de la ventana, en la etapa 4 se imputará con el promedio del mes anterior y el siguiente, y el pozo se marcará. Si faltan dos o más, el pozo se excluirá. Tomar el mes como 0 subestimaría Q12 en cerca de un doceavo, y excluir los pozos sacaría a una operadora de validación | 31 pozos marcados (1 de entrenamiento, 14 de validación, 16 de prueba); ninguno con dos o más faltantes |
| **R-D7** Meses en cero | 118 pozos de la población tienen al menos un mes con petróleo en 0 dentro de la ventana (paradas) | Q12 se cuenta en **meses calendario**: un mes en cero cuenta como mes y suma 0. **No se excluye** ningún pozo por su producción, porque sería seleccionar según el resultado y el error medido quedaría optimista. Se marca el «arranque irregular» (6 o más meses en cero) | 12 pozos marcados (8 de entrenamiento, 1 de validación, 3 de prueba) |
| **R-D8** Producción negativa | 1 fila de petróleo y 2 de gas, todas fuera de Vaca Muerta | Si un valor negativo cayera en una ventana, se tomaría como 0 | 0 casos en la población |
| **R-D9** `tef` > 31 días | 15 filas en todo el archivo, ninguna en las ventanas de Vaca Muerta | Sin acción. `tef` está prohibida como variable de entrada, porque es información posterior al pozo (fuga) | 0 casos |
| **R-D10** Filas rectificadas | 452 filas de Vaca Muerta, 171 dentro de las ventanas | Se usan los valores publicados, que ya son los corregidos. Queda como limitación: los datos pueden volver a cambiar | Sin exclusiones |
| **R-D11** Coordenadas | Un pozo tiene la latitud y la longitud invertidas | Es de la formación Agrio, fuera de la población. Regla general: si las coordenadas caen fuera de la caja de la cuenca, se marcan como faltantes | 0 casos en la población |
| **R-D12** Columnas no usadas | `profundidad` con valores imposibles, `vida_util` e inyección sin documentación | No se usan como entradas, así que no se corrigen | — |

### 4.2 Tabla de fractura

| Regla | Problema [V] | Decisión | Efecto |
|---|---|---|---|
| **R-F0** Sin fractura | Hay pozos petrolíferos 2016–2025 sin registro de fractura de Vaca Muerta | Se excluyen: sin diseño no hay entradas | 59 pozos |
| **R-F1** Duplicados exactos | 3 pozos con dos filas idénticas en diseño y fechas | Se conserva una | 3 filas eliminadas |
| **R-F2** Recargas | 2 pozos con dos filas de la misma fecha de inicio: una recarga corregida minutos después (ExxonMobil) y un pozo de gas de Tecpetrol | Se conserva la carga más reciente (`fecha_data`) | 2 filas eliminadas |
| **R-F3** Fechas | 33 fracturas terminan antes de empezar. 2 tienen inicio futuro (05/11 y 05/12/2026), con el día y el mes aparentemente invertidos [S] | Las fechas de fractura **no son variables de entrada**: solo sirven para ubicar la fractura en el tiempo. Se ignoran las fechas posteriores a la última carga (30/10/2026) y se toma la más temprana de las válidas | Los 2 casos futuros son pozos de 2026, fuera de la población |
| **R-F4** Fractura posterior a la producción | 15 registros empiezan más de 1 mes después del primer mes con petróleo. Hay refracturas: 4 pozos de Vista fracturados en 2020 y otra vez en 2026 | Un registro posterior no describe el pozo al terminarlo: se descarta (es fuga). Si es el **único** registro, el pozo se excluye porque su diseño original no se conoce. La tolerancia de 1 mes absorbe la resolución mensual | 2 pozos excluidos (uno de 2018 y uno de 2022); 4 refracturas descartadas en pozos que siguen en la población |
| **R-F5** Terminación en partes | 4 pozos de Tecpetrol (Fortín de Piedra) tienen la fractura dividida en dos registros consecutivos (diciembre de 2018 y enero de 2019) | Los registros previos a la producción se suman como una sola terminación: etapas, arena y agua se suman; rama, presión y potencia toman el máximo | 0 pozos de la población (son pozos de gas). La regla queda escrita para la etapa 4 |

### 4.3 Plausibilidad de las variables de diseño

**Principio.** Un valor imposible en una variable de diseño se **marca como faltante** y no se excluye el pozo. En la etapa 6, el pipeline lo imputará con valores aprendidos **solo del entrenamiento**. La rama es la excepción: es la variable central, define la población (pozos horizontales) y es el divisor del objetivo por metro (P2).

Los rangos se fijan por criterio físico y operativo [S]. La auditoría los contrasta con la distribución de las variables de diseño, que son entradas conocidas, y nunca con la producción ni con errores de modelos.

| Regla | Variable | Rango plausible | Fuera de rango → | Entren. | Valid. | Prueba |
|---|---|---|---|---|---|---|
| **R-P1** | Rama | 0 y sin «(h)» en la sigla: no es horizontal | excluir | 17 | 0 | 0 |
| **R-P1** | Rama | > 0 y menor que 500 m (ramas de 119 a 474 m: pilotos o errores) | excluir | 1 | 2 | 1 |
| **R-P2** | Rama | 0 con «(h)» en la sigla: rama faltante | excluir | 1 | 0 | 0 |
| **R-P3** | Etapas | espaciado (rama / etapas) entre 20 y 300 m | faltante | 1 | 0 | 1 |
| **R-P4** | Arena total | entre 0,3 y 10 t por metro | faltante | 0 | 2 | 1 |
| **R-P5** | Agua | entre 3 y 100 m³ por metro, y mayor que 0 | faltante | 0 | 2 | 1 |
| **R-P6** | Presión máxima | entre 5000 y 20.000 psi | faltante | 1 | 1 | 1 |
| **R-P7** | Potencia | entre 5000 y 100.000 hp | faltante | 85 | 29 | 37 |

![Plausibilidad de las variables de diseño](../resultados/auditoria/02_plausibilidad_histogramas.png)

**Lectura [V].** En las cuatro primeras variables casi todos los pozos caen bien adentro del rango plausible, y los pocos valores fuera de rango (triángulos) están lejos de la nube (la excepción es una presión de 20.473 psi, explicada más abajo): son errores de carga, no pozos con un diseño distinto. Por eso marcarlos como faltantes no cambia la distribución. La potencia es distinta: el pico aislado en 2000 hp son 146 pozos con exactamente el mismo valor (los 135 de Shell y los 11 de O&G Developments), lo que no se parece a un error aislado sino a un valor de relleno [S]. El gráfico usa los valores originales de los 1606 pozos, antes de marcarlos.

**Casos que explican los rangos [V]:**

- **Arena y agua.** Dos pozos de validación (2023) declaran unas 90.000 t de arena con agua 0: más de 30 t por metro, cuando lo habitual es de 2 a 6. Un pozo de prueba declara 5 etapas, 931 t de arena y 7188 m³ de agua en 3582 m: es un registro incompleto, y las tres variables quedan marcadas. Fuera de la población, dos pozos de gas repiten exactamente 537.185 m³ de agua; parece el total del PAD cargado en cada pozo [S].
- **Presión.** En la población hay dos valores imposibles para cualquier equipo (104.089 y 209.641 psi) y uno de 20.473 psi. Este último es la recarga conservada por R-F2 en un pozo de ExxonMobil, cuya carga anterior decía 12.792 psi.
- **Potencia.** Shell declara **2000 hp en todas sus fracturas**: un valor de relleno, porque en el resto de la población la mediana es de 40.000 hp (el 90 % central está entre unos 20.000 y 44.000 hp). O&G Developments hace lo mismo. Así, la potencia queda faltante en 151 pozos (9 %), concentrados en dos operadoras: el faltante está confundido con la operadora. **Pendiente para la etapa 3:** decidir si la potencia se usa como variable (ver §10).

![Valores marcados como faltantes, por operadora](../resultados/auditoria/02_faltantes_por_operadora.png)

**Lectura [V].** De los 162 valores marcados, 151 son de potencia, y 146 de esos corresponden a Shell (135 de 135 pozos) y O&G Developments (11 de 11). En las demás variables los marcados son casos sueltos repartidos entre operadoras. Esto muestra en una sola figura por qué la potencia es un problema de calidad confundido con la operadora (M2), y no un faltante al azar.

En el archivo original ninguna variable de diseño de la población tiene celdas vacías: rama, etapas, arena, agua, presión, potencia y tipo de terminación vienen completas [V]. Por lo tanto, los únicos faltantes son los 162 valores fuera de rango que marcan R-P3 a R-P7 (151 de ellos, de potencia). Las coordenadas de la población caen todas dentro de la cuenca [V].

## 5. Embudo de la población [V]

| Paso | Pozos |
|---|---:|
| Pozos de Vaca Muerta con producción de petróleo (R-D1) | 3193 |
| – no petrolíferos (R-D2) | 625 |
| – primera producción fuera de 2016–2025 (R-D4) | 826 |
| – sin 12 meses dentro del rango de datos (R-D5) | 53 |
| – sin registro de fractura de Vaca Muerta (R-F0) | 59 |
| – fractura solo posterior a la primera producción (R-F4) | 2 |
| – rama 0 sin «(h)»: no horizontales (R-P1) | 17 |
| – rama 0 con «(h)»: rama faltante (R-P2) | 1 |
| – rama menor que 500 m (R-P1) | 4 |
| **= Población auditada** | **1606** |

![Embudo de la auditoría](../informe/figuras/F03_embudo_auditoria.png)

**Lectura [V].** De los 3193 pozos con petróleo queda la mitad (1606). Dos reglas que no miran el diseño explican casi todo el recorte: R-D4 (826 pozos anteriores a 2016 o posteriores a 2025) y R-D2 (625 no petrolíferos) suman 1451 de las 1587 exclusiones (91 %). Las reglas sobre la fractura y la rama (R-F4, R-P1 y R-P2) excluyen solo 24 pozos. Ninguna regla usa la producción del primer año.

Entre los pozos gasíferos excluidos hay unos 35 pozos de Tecpetrol en Fortín de Piedra con rama 0 a pesar de ser horizontales. No afectan a la población de petróleo, pero son un ejemplo de rama faltante sistemática en una operadora.

## 6. ¿Los pozos anteriores a 2016 con rama 0 son otra población? [V]

Pozos petrolíferos de Vaca Muerta con registro de fractura, por año de primera producción:

| Año | Pozos | Rama 0 (%) | Sigla con «(h)» (%) | Etapas (mediana) | Rama si es > 0 (mediana, m) |
|---|---:|---:|---:|---:|---:|
| 2012 | 15 | 60,0 | 20,0 | 5 | 856 |
| 2013 | 96 | 93,8 | 5,2 | 5 | 422 |
| 2014 | 149 | 96,0 | 4,0 | 5 | 1165 |
| 2015 | 160 | 78,8 | 20,6 | 4 | 1261 |
| 2016 | 73 | 11,0 | 89,0 | 18 | 1411 |
| 2017 | 61 | 3,3 | 96,7 | 19 | 1476 |
| 2018 | 84 | 2,4 | 97,6 | 25 | 2000 |
| 2019 | 111 | 2,7 | 95,5 | 32 | 2218 |
| 2020 | 71 | 0,0 | 94,4 | 34 | 2207 |
| 2021 | 172 | 0,6 | 98,3 | 36,5 | 2536 |
| 2022 | 202 | 1,0 | 98,5 | 40 | 2581 |

Hasta 2015, casi todos los pozos tienen rama 0, no llevan «(h)» y tienen entre 4 y 5 etapas: son pozos verticales o direccionales de la etapa exploratoria. Desde 2016, nueve de cada diez son horizontales, con 18 etapas o más. **Conclusión:** los pozos anteriores a 2016 son otra población y se excluyen (R-D4). Los pocos pozos con rama 0 de 2016 en adelante son 18: los 17 sin «(h)» tienen el mismo perfil vertical y se excluyen por R-P1; el restante lleva «(h)» y se excluye por R-P2.

![Rama 0 y etapas por año, antes y después de 2016](../resultados/auditoria/02_pre2016.png)

**Lectura [V].** El corte de 2016 se ve en las dos variables a la vez. Los pozos con rama 0 pasan del 79–96 % en 2013–2015 al 11 % en 2016 y a 3 % o menos desde 2017. La mediana de etapas salta de 4–5 a 18 y sigue subiendo hasta 40 en 2022. No es una transición gradual: es un cambio de tipo de pozo, y por eso se excluye la población anterior y no se marca como faltante.

## 7. Conteos de la población [V]

### 7.1 Por año y partición

| Año | Partición | Pozos | Operadoras | Áreas | YPF (%) | Rama (mediana, m) | Etapas (mediana) | Arena (mediana, t) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 2016 | entrenamiento | 64 | 3 | 6 | 95,3 | 1411 | 18 | 4260 |
| 2017 | entrenamiento | 59 | 6 | 11 | 67,8 | 1476 | 19 | 3901 |
| 2018 | entrenamiento | 82 | 6 | 12 | 72,0 | 2000 | 25,5 | 5914 |
| 2019 | entrenamiento | 108 | 8 | 21 | 60,2 | 2218 | 32 | 7701 |
| 2020 | entrenamiento | 71 | 6 | 13 | 50,7 | 2207 | 34 | 7797 |
| 2021 | entrenamiento | 171 | 6 | 12 | 62,6 | 2536 | 37 | 8249 |
| 2022 | entrenamiento | 200 | 7 | 19 | 61,0 | 2581 | 40 | 9308 |
| 2023 | validación | 232 | 11 | 23 | 56,0 | 2700 | 44 | 10.226 |
| 2024 | prueba | 292 | 11 | 23 | 59,2 | 2880 | 46 | 10.866 |
| 2025 (ene.–oct.) | prueba | 327 | 9 | 23 | 61,5 | 3051 | 50 | 11.761 |

**Totales:** entrenamiento 755 · validación 232 · prueba 619 · total 1606 pozos, de 16 operadoras y 41 áreas.

![Pozos por año y operadora](../resultados/auditoria/02_pozos_por_anio_y_operadora.png)

**Lectura [V].** La cantidad de pozos por año se multiplica por cinco entre 2016 y 2025, y YPF tiene más de la mitad de los pozos en todos los años (entre 51 % y 95 %). Las cohortes de validación y prueba son más grandes que cualquier año de entrenamiento y tienen más operadoras, algo a tener en cuenta en el análisis de errores por operadora previsto para la etapa 10.

- **Concentración:** YPF tiene el 61,9 % de los pozos (994). Le siguen Vista (183), Shell (135) y Pan American Energy (124). Las otras 12 operadoras suman 170 pozos, y varias tienen menos de 10.
- **Tipo de terminación:** tapón y disparo 1267, punzado 271, camisas y punzados 56, camisas deslizables 12.
- **Deriva del diseño:** de 2016 a 2025 la rama mediana pasa de 1411 a 3051 m y la arena de 4260 a 11.761 t. El percentil 95 de la rama en entrenamiento es de **3143 m**. Lo supera el 15,5 % de los pozos de validación y el **36,7 %** de los de prueba. Solo el 1,5 % de la prueba supera la rama máxima del entrenamiento (4477 m). Esto confirma la motivación de P2 sin mirar la producción.

### 7.2 Comparación con los conteos preliminares de la propuesta

| | Propuesta (05/11, preliminar) | Auditoría |
|---|---|---|
| Pozos horizontales de petróleo 2016–2025 | 1550 | 1606 |
| Entrenamiento / validación / prueba | 734 / 217 / 599 | 755 / 232 / 619 |
| Participación de YPF | 63 % | 61,9 % |
| Prueba con rama mayor que el percentil 95 del entrenamiento | 36,2 % (umbral 3151 m) | 36,7 % (umbral 3143 m) |

Las diferencias son pequeñas (+4 %) y van en la dirección esperable de las reglas nuevas:

- la propuesta exigía «12 meses seguidos» con fila, y la auditoría conserva los 31 pozos con un mes sin declarar (R-D6);
- el tipo de pozo se resuelve con una regla explícita (R-D2);
- las fracturas duplicadas y posteriores se tratan con las reglas R-F1 a R-F5.

La reconciliación pozo por pozo queda para la etapa 4 (tarea 5 del plan). No cambia ninguna decisión de la propuesta.

## 8. Banderas que acompañan a cada pozo

No excluyen. Quedan en `02_pozos_auditoria.csv` para usarlas en la etapa 4 y en el análisis de errores (etapa 10):

- `mes_faltante_imputable` (31 pozos, R-D6);
- `arranque_irregular` (12 pozos, R-D7);
- `frac_mas_24m_antes`: la fractura empezó más de 24 meses antes de la primera producción (2 pozos de prueba). La mediana entre fractura y primera producción es de 2 meses, y el percentil 95, de 8;
- marcas de faltante por variable (`etapas_marcado`, `arena_t_marcado`, `agua_m3_marcado`, `presion_psi_marcado`, `potencia_hp_marcado`).

## 9. Relación con la Diplomatura

- **M3 (KDD).** Esta etapa cubre la selección (Vaca Muerta, petróleo, 2016–2025) y la limpieza (duplicados, inconsistencias, formatos, faltantes). La unión de tablas y el cálculo de Q12 son la transformación e integración de la etapa 4. Los datos son **secundarios**, porque los declaran las operadoras con otro fin, y tienen **ruido** (potencia de relleno, arena imposible).
- **M2 (calidad como fuente de sesgo).** Los problemas no se reparten al azar: la potencia faltante es casi toda de Shell; el mes sin declarar, de Shell; la rama faltante, de Tecpetrol. Por eso se prefiere marcar y no excluir, y se informa por operadora.
- **M4, Parte 2 (Pandas).** La lectura usa `read_csv(encoding="utf-8-sig")`. Cada exclusión queda registrada con su motivo en una columna (`motivo_exclusion`), en lugar de `dropna()`.
- **Fuga (Kapoor y Narayanan, 2023, leído solo en resumen).** R-F4 y R-D9 evitan usar información posterior a la terminación. R-D7 evita seleccionar pozos según su resultado.

## 10. Pendientes para las etapas siguientes

- **Etapa 3:**
  - decidir si la **potencia** entra como variable. Está faltante en el 9 % de los pozos, de forma confundida con la operadora, y no tiene una relación física directa con la producción. Opciones: excluirla, o imputarla con un indicador de faltante;
  - definir la variable «año» como año de primera producción;
  - agrupar las operadoras con pocos pozos (por ejemplo, «otras» si tienen menos de 10 en entrenamiento);
  - fijar el umbral del PAD aproximado (25 o 50 m);
  - confirmar Q12 en meses calendario con la imputación R-D6;
  - aclarar que la cohorte 2025 cubre enero a octubre.
- **Etapa 4:** aplicar las reglas tal como están escritas (R-D1 a R-D12, R-F0 a R-F5, R-P1 a R-P7), imputar el mes faltante y reconciliar con los 1550 pozos preliminares.
- **Etapa 5:** algunas áreas tienen pocos pozos de entrenamiento; definir el valor de respaldo de la referencia (por ejemplo, la mediana general).
- **Sin verificar:**
  - significado oficial de `profundidad` y `vida_util` (no se usan);
  - que la unificación de nombres de operadoras corresponde a las mismas compañías [S];
  - que los 2000 hp de Shell son un valor de relleno [S].

## 11. Archivos de la etapa

| Archivo | Contenido |
|---|---|
| `vm/src/02_auditoria.py` | Script reproducible: verifica huellas, aplica las reglas y genera las tablas (≈ 5 s) |
| `vm/notebooks/02_auditoria.ipynb` | El mismo código dividido en celdas comentadas, para recorrerlo paso a paso |
| `vm/resultados/auditoria/02_embudo.csv` | Embudo de la §5 |
| `vm/resultados/auditoria/02_conteos_por_anio.csv` | Tabla de la §7.1 |
| `vm/resultados/auditoria/02_plausibilidad.csv` | Marcas de faltante por variable y partición |
| `vm/resultados/auditoria/02_pre2016.csv` | Tabla de la §6 |
| `vm/resultados/auditoria/02_pozos_auditoria.csv` | Una fila por pozo de Vaca Muerta con petróleo: inclusión, motivo, partición y banderas (sin producción) |
| `vm/resultados/auditoria/02_resultados.json` | Cifras sueltas citadas en este documento; las tablas están en los CSV anteriores |
| `vm/documentacion/02_auditoria.md` | Este documento |
| `vm/resultados/auditoria/02_*.png` | Figuras agregadas el 16/11/2026 (plausibilidad, faltantes por operadora, pre-2016, pozos por año y operadora), generadas por `vm/src/figuras_entregables/` |
| `vm/informe/figuras/F03_embudo_auditoria.png` | Embudo de la §5 en forma gráfica |

**Ejecución:** `cd vm` y después `python src/02_auditoria.py`. Requiere Python 3 con pandas y numpy.
