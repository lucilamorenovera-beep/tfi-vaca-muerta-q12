---
title: "Etapa 1 · Descarga y comprensión de las fuentes de datos"
subtitle: "TFI · Producción de petróleo del primer año (Q12) de pozos horizontales nuevos de Vaca Muerta"
---

**Universidad Nacional de Cuyo · Facultad de Ingeniería · Diplomatura de Posgrado en Inteligencia Artificial**

**Estudiante:** Lucila Moreno · **Tutor:** Reynier Leyva La O · **Fecha:** 9 de noviembre de 2026

> **Declaración de uso de IA generativa (consigna §8).** Este documento, el script `src/01_inspeccion_fuentes.py`, el perfil `01_perfil_columnas.csv`, el diccionario `diccionario.csv` y `fuente.json` fueron generados con IA generativa (Claude, Anthropic). Cada cifra sale de leer los originales congelados el 05/11/2026. La estudiante copió y verificó los originales, eligió la versión de los datos, aportó las URL del portal, comparó el registro de fractura del pozo de ejemplo con el CSV y lo explicó con sus palabras (condición de avance cumplida el 09/11/2026). **Figuras agregadas el 16/11/2026** (generadas con IA con `src/figuras_entregables/`, a pedido de la estudiante): no cambian ninguna cifra, regla ni decisión de la etapa.

Archivos relacionados: `fuente.json` (procedencia y huellas), `diccionario.csv` (70 columnas), `01_perfil_columnas.csv` (estadísticas por columna) y `src/01_inspeccion_fuentes.py` (el script que las calcula).

**Marcas:** [V] verificado con los datos; [S] supuesto o criterio propio, sin documentación oficial.

## 1. Qué datos hay y de qué versión

Son dos CSV de la Secretaría de Energía, publicados con licencia CC BY 4.0. Se usa la versión descargada el **05/11/2026** y queda congelada para todo el TFI. Las huellas SHA-256 actuales coinciden con las que se registraron ese día [V], así que los archivos no cambiaron desde la descarga.

| | Producción no convencional (`noconv.csv`) | Fractura, Adjunto IV (`fractura.csv`) |
|---|---|---|
| Qué es una fila | un pozo en un mes | una fractura de un pozo |
| Filas / columnas | 431.322 / 40 [V] | 5062 / 30 [V] |
| Pozos distintos | 5164 [V] | 4818 [V] |
| Período | 2006-01 a 2026-09 [V] | fracturas de 2006 a 2026; última carga el 30/10/2026 [V] |
| Alcance | solo recursos no convencionales, cuatro cuencas | todas las formaciones y cuencas, convencional y no convencional |

**Formato (igual en los dos) [V]:**

- separador: coma;
- codificación: UTF-8 con BOM (una marca invisible al inicio del archivo; por eso se lee con `encoding="utf-8-sig"`);
- decimal: punto;
- fechas: `AAAA-MM-DD`;
- booleanos: `t` y `f`.

![Cobertura temporal de las dos fuentes](../resultados/fuentes/01_cobertura_temporal.png)

**Lectura [V].** La cantidad de pozos de Vaca Muerta con fila de producción crece casi sin pausa desde 2013 y llega a 3439 en 2026-09 (5137 sumando todas las formaciones). Antes de 2013 casi no hay pozos de Vaca Muerta, lo que anticipa que la población útil empieza más tarde (la auditoría de la etapa 2 confirmará el corte en 2016). La caída puntual de 2024-09 queda registrada como irregularidad a revisar en la auditoría de la etapa 2. Los registros de fractura de Vaca Muerta crecen en el mismo período, con una caída marcada en 2020 [S: coincide con la pausa de actividad de ese año; no se verificó la causa].

## 2. Tres conceptos de dominio

Un pozo de Vaca Muerta baja en vertical hasta la formación y después gira y avanza en horizontal dentro de ella.

- **Rama horizontal** (`longitud_rama_horizontal_m`): es ese tramo horizontal, medido en metros. Es la parte del pozo que toca la roca productora: cuanto más larga, más roca drena. Según los conteos preliminares de la propuesta, la mediana pasó de unos 1400 m (2016) a unos 3000 m (2025), cifras que se confirmarán en la auditoría de la etapa 2. En los pozos verticales vale 0.
- **Etapas de fractura** (`cantidad_fracturas`): la rama no se fractura toda de una vez. Se divide en tramos y en cada uno se bombea agua a muy alta presión para abrir fisuras en la roca. Cada tramo es una etapa. Más etapas en la misma rama significan fisuras más juntas.
- **Arena de sostén** (`arena_bombeada_nacional_tn` + `arena_bombeada_importada_tn`): es la arena que viaja con el agua y queda dentro de las fisuras. Cuando se deja de bombear, la presión baja y las fisuras se cerrarían; la arena las mantiene abiertas para que el petróleo fluya hacia el pozo. Se mide en toneladas. La arena total es la suma de nacional e importada.

Las variables «por metro» del diseño (arena por metro, etapas por metro, agua por metro) se llaman **intensidades**: dividen cada cantidad por la longitud de la rama para comparar pozos de distinto largo.

![Esquema de un pozo horizontal fracturado](../informe/figuras/F01_esquema_pozo_horizontal.png)

**Lectura [V].** En el pozo ejemplo la rama mide 2537 m y se divide en 42 etapas, unas 60 m por etapa; las 9723 t de arena (9666 nacionales y 57 importadas) dan 3,8 t por metro. Esa es la geometría conocida al terminar el pozo que se usará como entrada; el caudal y la declinación se miden después y quedan fuera.

## 3. Un pozo de ejemplo: YPF.Nq.SOil-401(h)

Este es el ejercicio de la condición para avanzar. Pozo `idpozo` 162080, de YPF, en el área Loma Campana (Neuquén). La «(h)» de la sigla indica que es horizontal.

### 3.1 Su registro de fractura (una fila de `fractura.csv`) [V]

| Columna | Valor | Lectura |
|---|---|---|
| `formacion_productiva` | vaca muerta | se fracturó Vaca Muerta |
| `longitud_rama_horizontal_m` | 2537 | rama de 2,5 km, típica de 2020–2021 |
| `cantidad_fracturas` | 42 | 42 etapas: una cada 60 m de rama, aproximadamente |
| `tipo_terminacion` | Tapón disparo | técnica habitual en Vaca Muerta: se aísla cada etapa con un tapón y se perfora la cañería con disparos [S] |
| `arena_bombeada_nacional_tn` + `importada` | 9666 + 57 = 9723 t | casi toda la arena es nacional; unas 3,8 t por metro de rama |
| `agua_inyectada_m3` | 61.132 m³ | unos 24 m³ de agua por metro de rama |
| `presion_maxima_psi` | 11.934 psi | unos 823 bar (1 psi ≈ 0,069 bar) |
| `potencia_equipos_fractura_hp` | 40.000 hp | potencia total de las bombas |
| `fecha_inicio_fractura` / `fecha_fin_fractura` | 12/03/2020 – 26/11/2020 | ocho meses: es más largo de lo habitual [S: coincide con la pausa de actividad de 2020] |

### 3.2 Su primera fila de producción (`noconv.csv`) [V]

| Columna | Valor | Lectura |
|---|---|---|
| `anio`, `mes` | 2021, 1 | enero de 2021 |
| `prod_pet` | 2520,74 | 2520,74 m³ de petróleo en el mes (unos 15.900 barriles; 1 m³ ≈ 6,29 bbl) |
| `prod_gas` | 415,06 | 415.060 m³ de gas (la columna está en **miles** de m³) |
| `prod_agua` | 558,85 | 558,85 m³ de agua producida (en buena parte, agua de la fractura que vuelve) |
| `tef` | 24,08 | produjo 24 de los 31 días: es su primer mes |
| `tipoextraccion` | Surgencia Natural | el petróleo sube solo, por la presión del reservorio |
| `tipoestado` | Extracción Efectiva | el pozo estaba produciendo |
| `tipopozo` | Petrolífero | se declara como pozo de petróleo |
| `coordenadax`, `coordenaday` | −68,624; −38,355 | longitud y latitud de la boca del pozo |

**Primeros meses de petróleo (m³) [V]:** 2521 (ene) → 3262 → 7483 (mar, máximo) → 6643 → 5958 → 5034 → 4644 → 4151 → 3490 → 3551 → 3167 → 2871 (dic). El caudal sube los primeros meses y después cae: es la **declinación** típica de los pozos no convencionales. El objetivo del TFI, Q12, es la suma de estos primeros doce meses. Se calcula en la etapa 4.

### 3.3 Cómo se conectan

- Las dos tablas comparten `idpozo`. Esa es la clave para unirlas en la etapa 4. También comparten `sigla`, pero hay siglas repetidas en distintos pozos (sección 6), así que no sirve como clave.
- La fractura (marzo a noviembre de 2020) termina antes de la primera producción (enero de 2021). Ese es el orden esperado; la auditoría revisa los pozos donde no se cumple.
- Lo que se sabe **antes** de producir (fractura, área, operadora, ubicación) son las variables de entrada. Lo que se mide **después** (`tef`, `tipoextraccion`, `tipoestado`, agua y gas producidos) está prohibido como entrada, porque sería fuga de información.

## 4. Columnas que se van a usar

Para el detalle, ver `diccionario.csv`. La columna `uso_previsto` es preliminar: el diseño se congela en la etapa 3.

- **Producción:** `idpozo`, `anio`, `mes`, `prod_pet` (objetivo), `formacion`, `cuenca`, `tipopozo`, `sub_tipo_recurso` (filtros), `empresa` (operadora), `areapermisoconcesion` (área), `coordenadax`, `coordenaday`. Para auditar: `tef`, `tipoestado`, `rectificado`.
- **Fractura:** `idpozo`, `longitud_rama_horizontal_m`, `cantidad_fracturas`, las dos columnas de arena, `agua_inyectada_m3`, `presion_maxima_psi`, `potencia_equipos_fractura_hp`, `tipo_terminacion`, `fecha_inicio_fractura` y `fecha_fin_fractura`, más `formacion_productiva` y `cuenca` como filtros.

En la tabla de producción no hay una columna de «fecha de terminación». La primera producción sale del primer mes con petróleo; la fecha de fractura sale de la tabla de fractura.

![Valores vacíos en las columnas que se van a usar](../resultados/fuentes/01_faltantes_columnas.png)

**Lectura [V].** Las columnas que se van a usar casi no tienen celdas vacías. En producción, `tipopozo` y `tipoestado` faltan en 621 filas (0,14 %) y `sub_tipo_recurso` en 460 (0,11 %). En fractura, solo la potencia falta en 51 registros (1,01 %). Que no haya vacíos no significa que los datos estén bien: los problemas de calidad de estos archivos son sobre todo valores imposibles o inconsistentes (rama 0, presiones absurdas, cambios de operadora), que se listan en la §6 y se resuelven en la auditoría.

## 5. ¿Se puede identificar el PAD? (pendiente heredado de la etapa 0)

Un **PAD** es la locación en superficie desde la que se perforan varios pozos vecinos. Ninguna columna lo indica y ninguna sigla lo menciona [V]. Pero las coordenadas permiten aproximarlo:

- Cada pozo tiene un único par de coordenadas, constante en todos sus meses [V].
- En los 2667 pozos horizontales de Vaca Muerta (de petróleo y de gas) con fractura y producción, la distancia al pozo más cercano tiene una mediana de **10 m**, y el 93 % tiene un vecino a menos de 25 m [V]. Las ramas, en cambio, están separadas por cientos de metros. Por lo tanto, las coordenadas son de la **boca del pozo** y los pozos de un mismo PAD aparecen pegados en superficie.
- Si se agrupan los pozos que están a menos de 50 m entre sí, salen 827 grupos, casi todos de 1 a 6 pozos [V]. Ese tamaño es compatible con PADs reales [S].

![Distancia al pozo más cercano](../resultados/fuentes/01_vecino_mas_cercano.png)

**Lectura [V].** La distribución tiene un pico muy marcado entre 5 y 20 m: es la separación típica entre bocas de pozo de una misma locación. Muy pocos pozos tienen su vecino más cercano entre 50 y 1000 m. Por eso un umbral de 25 o 50 m separa bien los pozos del mismo PAD de los de otras locaciones; el 96 % tiene un vecino a menos de 50 m.

**Conclusión:** el bootstrap por PAD es viable, usando un PAD aproximado por cercanía de coordenadas. El umbral (25 o 50 m) y la regla exacta se fijan en la etapa 3.

## 6. Problemas vistos al mirar los datos (para la auditoría, etapa 2)

Se registran acá sin decidir nada; la regla para cada uno se escribe en la etapa 2.

1. Una fractura con fecha futura (05/12/2026) [V].
2. 15 filas pozo-mes con más de 31 días efectivos (máximo 79,3) [V].
3. Producción negativa: 1 fila de petróleo y 2 de gas [V].
4. Un pozo con las coordenadas invertidas (70 filas con longitud mayor que −50) [V].
5. Profundidad mayor que 8000 m en 4 pozos (máximo 378.939 m) [V].
6. 13 fracturas con presión mayor que 20.000 psi (máximo 209.641) [V].
7. 51 fracturas sin potencia [V].
8. 936 pozos cambian de `tipopozo` y 1006 cambian de `empresa` entre meses [V]. Hay que decidir qué mes manda (por ejemplo, el de la primera producción).
9. 694 filas rectificadas [V].
10. 167 siglas corresponden a más de un `idpozo` [V]: la unión de tablas se hace por `idpozo`, nunca por `sigla`.
11. Pozos con más de un registro de fractura (la propuesta contó 14 en Vaca Muerta), pozos con rama 0 y pozos de fractura sin producción no convencional (803 en todas las cuencas) [V].

## 7. Lo que queda sin verificar

- El significado oficial de `profundidad` (¿profundidad medida total o vertical?), `vida_util` y las unidades de las columnas de inyección. El portal publica un PDF de descripción para el dataset de fractura que no se leyó. Ninguna de estas columnas se usa como variable de entrada.
- El sistema de coordenadas: se supone EPSG:4326 (grados de latitud y longitud), que es lo que indica el portal para el shapefile de pozos.
