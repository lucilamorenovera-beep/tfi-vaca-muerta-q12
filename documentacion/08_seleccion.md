---
title: "Etapa 8 · Objetivo por metro de rama (P2) y selección del modelo"
subtitle: "TFI · Producción de petróleo del primer año (Q12) de pozos horizontales nuevos de Vaca Muerta"
---

**Universidad Nacional de Cuyo · Facultad de Ingeniería · Diplomatura de Posgrado en Inteligencia Artificial**

**Estudiante:** Lucila Moreno · **Tutor:** Reynier Leyva La O · **Fecha:** 19/11/2026 (corrección de la §8: 20/11/2026)

> **Declaración de uso de IA generativa (consigna §8).** Este documento, los scripts `src/08_comun.py`, `src/08_referencia_ridge_b.py`, `src/08_random_forest_b.py`, `src/08_lightgbm_b.py`, `src/08_tabpfn.py`, `src/08_tabicl.py` y `src/08_seleccion.py`, los notebooks `notebooks/08_formas_b_y_seleccion_colab.ipynb`, `08b_transformers_y_seleccion_colab.ipynb`, `08c_tabpfn_colab.ipynb` y `08d_tabicl_colab.ipynb`, los gráficos, los archivos `*_b*`, `tabpfn_*`, `tabicl_*` y `08_*` de `resultados/validacion/`, la configuración `config/08_modelo_final.json` y la adenda 03 fueron generados con IA generativa (Claude, Anthropic). La estudiante ejecutó en Google Colab, sin modificar el código, Random Forest (b), LightGBM (b), TabPFN y TabICL, y repitió allí la referencia (b), Ridge (b) y la selección como verificación. Se trabajó sobre `datos/procesados/tabla_pozos.csv` con la huella SHA-256 verificada antes de leer, con el diseño congelado (versión 2) y sus adendas 01 y 03. La estudiante es responsable de su pertinencia.

**Marcas:** [V] verificado con los datos; [S] supuesto o criterio propio; [D] decisión de la estudiante.

## 1. Objetivo y resultado en una línea

Responder P2 en validación (¿mejora la predicción si se predice la producción por metro de rama y se multiplica por la longitud?) y aplicar la regla de selección del diseño (§9) para dejar fijado el modelo que va a la prueba 2024–2025.

**Resultado:** la regla elige la **referencia por área (a)**, la mediana de Q12 del área. Ninguno de los once candidatos le gana de forma significativa según el bootstrap por PAD, ni con el promedio de las cinco semillas ni con ninguna semilla por separado. El de menor MAE es TabICL (a) (9.447 m³ frente a 10.698 m³), pero el intervalo de su diferencia con la referencia contiene el cero [V]. Con los ocho candidatos originales del diseño, sin la adenda 03, la regla elige lo mismo [V].

**Diagnóstico (§7):** el límite no parece estar en el modelo, sino en la información disponible. Las variables públicas no describen la roca en la que navega el pozo, y no existe geología pública por pozo. Las dos aproximaciones públicas que se identificaron (nivel de navegación de las trayectorias y variables de vecinos) quedan como trabajo futuro.

## 2. Los doce candidatos

El diseño fijaba ocho candidatos: cuatro modelos × dos formas del objetivo. La **adenda 03** (19/11/2026) sumó dos modelos fundacionales para tablas, TabPFN v2 y TabICLv2, a pedido del tutor, después de ver que ninguno de los ocho le ganaba a la referencia y antes de correrlos [D].

| Forma | Qué aprende el modelo | Cómo vuelve a Q12 |
|---|---|---|
| (a) directa | log(Q12) | exp(predicción) |
| (b) por metro | log(Q12 / rama) | exp(predicción) × rama |

| Candidato | Hiperparámetros (elegidos con los pliegues 2021 y 2022) | Dónde se corrió |
|---|---|---|
| Referencia (a) y (b) | — (umbral de respaldo: 5 pozos) | entorno de Claude (etapa 5 y etapa 8); (b) repetida en Colab |
| Ridge (a) | `alpha` 100 | entorno de Claude (etapa 6) |
| Ridge (b) | `alpha` 100 | entorno de Claude; repetido en Colab |
| Random Forest (a) | `max_features` 0,33 · `min_samples_leaf` 1 | Colab (etapa 7) |
| Random Forest (b) | `max_features` 0,33 · `min_samples_leaf` **5** | Colab |
| LightGBM (a) y (b) | `num_leaves` 7 · 300 árboles | Colab (etapa 7 y etapa 8) |
| TabPFN (a) y (b) | ninguno (pesos v2, valores por defecto) | Colab, GPU T4, `tabpfn` 10.2.0 |
| TabICL (a) y (b) | ninguno (valores por defecto) | Colab, GPU T4, `tabicl` 2.2.0 |

Todos usan las mismas 14 entradas, la misma partición y, menos la referencia, ajustan sin los 8 pozos con arranque irregular (adenda 01). Los modelos con pasos aleatorios usan las semillas 0 a 4 y todas las decisiones usan el MAE promedio de las cinco. La referencia (b) usa los 755 pozos de entrenamiento, igual que la (a) [S].

**Verificaciones [V].** La referencia (b) y Ridge (b) dan lo mismo en Colab y en el entorno de Claude (diferencia máxima 4·10⁻¹¹ m³). El código de la etapa 8 en forma (a) reproduce exactamente Ridge (a) de la etapa 6. Verificación a mano de la referencia (b) en el pozo 163810 (Bajada del Palo Oeste, 55 pozos de entrenamiento en el área): 19,927 m³/m × 3048 m = 60.738 m³, frente a 70.757 m³ observados. La selección corrida en Colab y en el entorno de Claude da tablas idénticas. Ningún modelo pidió registro ni token (adenda 03, §3).

## 3. Resultados en validación 2023 [V]

| # | Candidato | MAE (m³) | Desvío entre semillas | Error abs. mediano | Error rel. mediano | Sesgo medio | R² |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | Referencia (a) | 10.698 | — | 8.978 | 24,7 % | −3.025 | −0,033 |
| 2 | Referencia (b) | 10.155 | — | 7.937 | 18,8 % | +3.874 | 0,088 |
| 3 | Ridge (a) | 11.272 | — | 7.885 | 19,7 % | +6.605 | −0,171 |
| 4 | Ridge (b) | 10.210 | — | 7.074 | 18,2 % | +4.612 | 0,062 |
| 5 | Random Forest (a) | 9.994 | 27 | 8.412 | 21,9 % | +4.339 | 0,171 |
| 6 | Random Forest (b) | 10.026 | 30 | 7.607 | 18,4 % | +5.396 | 0,140 |
| 7 | LightGBM (a) | 10.205 | 85 | 7.949 | 20,1 % | +5.132 | 0,113 |
| 8 | LightGBM (b) | 10.287 | 90 | 8.230 | 19,5 % | +5.742 | 0,128 |
| 9 | TabPFN (a) | 9.477 | 134 | 7.487 | 19,4 % | +3.756 | 0,243 |
| 10 | TabPFN (b) | 9.631 | 111 | 7.944 | 18,7 % | +4.443 | 0,217 |
| 11 | **TabICL (a)** | **9.447** | 68 | 7.671 | 19,2 % | +2.691 | 0,222 |
| 12 | TabICL (b) | 9.525 | 38 | 7.286 | 18,0 % | +4.423 | 0,223 |

El número es el orden de simplicidad del §9 ampliado por la adenda 03. Las métricas de los modelos con semillas son el promedio de las cinco.

![MAE de los doce candidatos y diferencia con la referencia (a)](../resultados/validacion/08_candidatos.png)

**Lectura.** A la izquierda, el MAE de cada candidato; los puntos son las cinco semillas y casi se superponen, así que el azar del entrenamiento no cambia la comparación. Los cuatro *transformers* son los de menor error (9,4 a 9,6 mil m³), seguidos por los árboles (10,0 a 10,3) y por las formas (b) de la referencia y de Ridge (10,2). A la derecha, la diferencia de cada uno con la referencia (a) y su intervalo del 95 %: **todos los intervalos cruzan el cero**. Los *transformers* son los que más se acercan: el extremo superior queda entre +310 y +630 m³. Todos los modelos de aprendizaje sobrestiman 2023 (sesgo positivo); la referencia (a) es la única que subestima.

## 4. Regla de selección (§9 del diseño, con la adenda 03)

1. **Ganador por MAE:** TabICL (a), 9.447 m³.
2. **Preferencia por lo simple:** se compara con el más simple de todos, la referencia (a): MAE(referencia (a)) − MAE(TabICL (a)) = +1.251 m³, IC 95 % [−310; +2.919]. El intervalo contiene el cero → **no significativa** → la regla se detiene en el primer paso.
3. **Elegido: referencia por área (a).**

**Con los ocho candidatos originales** (lo que habría pasado sin la adenda 03): ganador Random Forest (a), 9.994 m³; diferencia con la referencia (a) +704 [−832; +2.235], no significativa → también la referencia (a) [V]. La adenda 03 no cambió la elección.

**Qué significa.** El bootstrap por PAD dice que, con los 63 PAD de validación, una ventaja de 1.251 m³ por pozo todavía se puede explicar por qué pozos tocaron en 2023: en el 94 % de las réplicas TabICL (a) le gana a la referencia, pero en el 6 % pierde, y el intervalo del 95 % llega hasta +310. Con este tamaño de validación, los intervalos miden unos ±1.700 m³: para ser significativo, un modelo tendría que bajar el MAE en alrededor del 16 % respecto de la referencia. Ninguno lo logra. No quiere decir que los modelos no sirvan; quiere decir que **con estos datos no se puede afirmar que sean mejores que la curva tipo simple**. Es un resultado válido y estaba previsto en el diseño (§9, paso 4).

Una lectura posible, que se discute en el informe: el límite parece estar en la información disponible (sin variables geológicas, M4: error irreducible) y en el tamaño de la validación, no en la flexibilidad del modelo. Doce candidatos muy distintos (lineales, árboles, *transformers*) quedan todos dentro de la misma banda [S].

## 5. P2: ¿mejora la forma por metro? [V]

| Modelo | Todos (232): MAE (a) → (b) | Diferencia (b) − (a), IC 95 % | Ramas > 3143 m (36): MAE (a) → (b) | Diferencia (b) − (a), IC 95 % |
|---|---|---|---|---|
| Referencia | 10.698 → 10.155 | −543 [−2.396; +1.280] | 15.916 → **9.501** | −6.416 [−13.174; +873] |
| Ridge | 11.272 → **10.210** | **−1.062 [−1.746; −407]** | 14.850 → **10.619** | **−4.231 [−7.598; −781]** |
| Random Forest | 9.994 → 10.026 | +32 [−511; +591] | 10.446 → 11.468 | +1.022 [−1.511; +3.148] |
| LightGBM | 10.205 → 10.287 | +82 [−401; +535] | 11.748 → 11.739 | −9 [−2.210; +1.722] |
| TabPFN | 9.477 → 9.631 | +154 [−210; +543] | 10.443 → 10.411 | −32 [−1.143; +842] |
| TabICL | 9.447 → 9.525 | +78 [−333; +497] | 10.815 → 10.482 | −333 [−1.647; +940] |

En negrita, las mejoras significativas o grandes. En ramas largas, el bootstrap se hace solo con los PAD de esos 36 pozos.

![P2: MAE de las formas (a) y (b), en todos los pozos y en ramas largas](../resultados/validacion/08_p2_forma_b_vs_a.png)

**Lectura.** La forma por metro ayuda a los modelos que no sabían usar bien la rama, y no cambia nada en los que ya la usaban:

- **Referencia.** La forma (a) le da el mismo valor a todos los pozos de un área, tengan 2000 o 4000 m de rama, así que subestima mucho las ramas largas (sesgo −14.429 m³ en esos 36 pozos). Multiplicar por la rama le agrega un dato que antes ignoraba: el error en ramas largas baja de 15,9 a 9,5 mil m³. El intervalo roza el cero porque son solo 36 pozos.
- **Ridge.** Es lineal: en la forma (a) tiene que aprender con rectas el efecto de la rama y la tendencia del año, y sobrestima. La forma (b) le da hecha la relación «más rama, más producción», y es la **única mejora significativa** de P2.
- **Árboles y *transformers*.** Son flexibles: dentro del rango de entrenamiento ya aprenden solos cómo cambia Q12 con la rama (la rama sigue siendo una entrada en las dos formas). Dividir por la rama no les agrega información.

**Por qué P2 no termina de responderse en validación.** La forma (b) está pensada sobre todo para las ramas **más largas que todas las de entrenamiento**, donde los árboles quedan planos (etapa 7). En validación no hay ninguna: la rama más larga de 2023 mide 4343 m y la máxima de entrenamiento, 4477 m. En la prueba hay 9 de 619 por encima (solo se leyó la rama). Por eso el diseño (§10, paso 4) vuelve a medir P2 en la prueba.

![Curvas del pozo típico con la rama variando, formas (a) y (b) (figura de defensa F14)](../resultados/validacion/08_curva_rama_formas.png)

**Lectura.** Pozo típico del entrenamiento (2022) con la rama variando y la arena, el agua y las etapas por metro fijas. La zona gris son ramas más largas que todas las de entrenamiento. La referencia (a) es una recta horizontal: no mira la rama. Los árboles en forma (a) se aplanan en la zona gris; LightGBM queda clavado en 61.088 m³ desde unos 4250 m. En forma (b), todos siguen creciendo con la rama, porque la multiplicación está fuera del modelo. Un hallazgo nuevo: **los dos *transformers* siguen creciendo en la zona gris incluso en forma (a)** (TabICL (a) llega a 80.789 m³ a 5000 m; TabPFN (a), a 69.794), es decir, no tienen el techo de los árboles. Ridge (a) crece demasiado (102.052 m³), porque extrapola una curva exponencial en log.

## 6. Error por operadora [V]

![MAE por operadora: YPF frente al resto](../resultados/validacion/08_mae_por_operadora.png)

| Candidato | YPF (130 pozos) | Resto (102 pozos) |
|---|---:|---:|
| Referencia (a) | 9.769 | 11.883 |
| Referencia (b) | 8.500 | 12.266 |
| Ridge (b) | 8.442 | 12.463 |
| Random Forest (a) | 8.319 | 12.129 |
| TabPFN (a) | 8.163 | **11.151** |
| TabICL (a) | 8.012 | 11.275 |
| TabICL (b) | **7.885** | 11.614 |

**Lectura.** Todos los candidatos aciertan mejor en los pozos de YPF que en los del resto, entre 2 y 4 mil m³ por pozo. YPF tiene el 65 % de los pozos de entrenamiento, así que los modelos conocen mejor su forma de completar pozos (M2: sesgo hacia la operadora dominante). Las formas (b) y los árboles mejoran YPF pero no el resto, donde quedan iguales o peores que la referencia. **Los *transformers* son los únicos que mejoran también el resto de las operadoras** (TabPFN (a): 11.151 frente a 11.883 m³). Esto se retoma en el análisis de errores (etapa 10) y en la sección de ética del informe.

## 7. Diagnóstico: ¿falta modelo o falta información?

### 7.1 Lo que se probó

Se probaron doce candidatos de cuatro familias distintas: una mediana por área, un modelo lineal regularizado (Ridge), dos tipos de árboles (Random Forest y LightGBM) y dos modelos fundacionales preentrenados (TabPFN y TabICL). Cada uno se probó en dos formas del objetivo, y los que tienen pasos aleatorios con cinco semillas. **Ninguno le gana a la referencia por área de forma significativa** (§3 y §4). Todos quedan en la misma banda: entre 9,4 y 11,3 mil m³ de MAE y entre 7,1 y 9,0 mil m³ de error absoluto mediano [V].

**Lectura.** Si el límite fuera la flexibilidad del modelo, los más flexibles (árboles y *transformers*) se habrían separado con claridad de la mediana por área. Se acercan (los *transformers* bajan el MAE entre 10 y 12 %), pero sin alcanzar la diferencia que el bootstrap exige con 63 PAD, que es de alrededor del 16 %. El diagnóstico es que **el límite está en la información de entrada**: las variables públicas describen dónde está el pozo y cómo se fracturó, pero no la roca en la que navega. En términos del M4, es error irreducible respecto de las variables disponibles: ningún modelo puede recuperar la información que no está en X [S].

### 7.2 Búsqueda de información adicional (19/11/2026)

Para comprobar si existía información pública que redujera ese límite, se buscaron fuentes con datos geológicos o de subsuelo por pozo. Resultado:

| Fuente | Qué aporta | Decisión | Motivo |
|---|---|---|---|
| Datos geológicos medidos por pozo: perfiles, testigos de roca (materia orgánica, porosidad, mineralogía), presión de formación, sísmica | Calidad de la roca en cada pozo | **No disponible** | Son de las operadoras y no se publican como datos abiertos. Los antecedentes que los usan trabajan con datos propios (Ochoa et al., 2022, Equinor) |
| Mapas regionales de espesor, materia orgánica y madurez (trabajos del IAPG) y mapa provincial de ventanas de fluidos | Propiedades regionales de la roca | **Descartada** | Son figuras, no tablas por pozo. Habría que digitalizarlos y cruzarlos por coordenadas: es un trabajo largo, con error de digitalización, que no llega a tiempo |
| Hojas geológicas del SEGEMAR (escala 1:250.000) | Geología **de superficie** | **Descartada** | Vaca Muerta está a miles de metros de profundidad: la geología de superficie no describe la roca productiva |
| Listado «Capítulo IV - Pozos» y shapefile de pozos (Secretaría de Energía) | Coordenadas, profundidad declarada, estado | **Descartada** | La información útil ya está en la tabla de pozos |
| Bases comerciales (Enverus, Wood Mackenzie) | Geología y datos de pozo completos | **Descartada** | Son pagas y no se pueden redistribuir ni reproducir |
| **Trayectorias de Pozo Vaca Muerta** (Secretaría de Energía, datos.gob.ar, desde el 09/12/2024) | Nivel de navegación dentro de Vaca Muerta, profundidad de inicio de navegación, largo de rama y PAD | **Viable, no incorporada** | Es la única fuente pública que se acerca a la geología por pozo. Hay señal (Q12 por metro distinto según el nivel de navegación, calculado solo con entrenamiento y validación), pero la cobertura en prueba es de solo el 34,6 %, y en YPF de 59 de 374 pozos (auditoría de OpenCode/Hy4 Flash del 19/11, no reproducida por Claude). Imputar el faltante sería inventar el dato justo en la prueba. Además exigía una nueva adenda posterior a la validación, y el portal no especifica la licencia. No se incorporó por decisión de la estudiante [D] |
| **Variables de vecinos**, calculadas con la tabla actual: productividad y relación gas-petróleo de los pozos cercanos que ya completaron sus 12 meses, y cantidad de pozos previos cercanos (interferencia o efecto *parent-child*) | Indicador indirecto de la calidad local de la roca y de la competencia entre pozos | **Viable, no incorporada** | El diseño las preveía (§4.2), pero no se incluyeron entre las entradas. Señal débil: Spearman 0,162 entre el Q12 por metro del vecino y el del pozo con corte temporal estricto, menor que el de la rama (0,324); la cantidad de pozos previos del PAD es cero en 210 de 232 pozos de validación (auditoría de OpenCode/Hy4 Flash del 19/11, no reproducida por Claude). Sumarlas era un cambio posterior a la validación. No se incorporaron por decisión de la estudiante [D] |

**Importante:** las dos últimas fuentes **no se probaron como entradas de los modelos**: solo se midió su cobertura y su relación con el objetivo, así que no se sabe con certeza si habrían mejorado los modelos. Se dejaron fuera para no seguir agregando cambios después de ver la validación, cada uno con su chance de mejorar por azar, y para llegar a la prueba con el protocolo intacto [D].

### 7.3 Diagnóstico de heterogeneidad por tipo de pozo (etapa 1 del pedido del tutor)

A pedido del tutor se calculó, para cada tipo de pozo, qué candidato tuvo el menor MAE en validación 2023. Fuente: `resultados/router/diagnostico_grupos.csv` (promedio de las cinco semillas).

| Tipo de pozo | n | Mejor candidato | MAE (m³) | Referencia (a) | Diferencia |
|---|---:|---|---:|---:|---:|
| Rama > 3143 m | 36 | Referencia (b) | 9.501 | 15.916 | −6.416 |
| Rama ≤ 3143 m | 196 | TabICL (a) | 9.196 | 9.740 | −544 |
| YPF | 130 | TabICL (b) | 7.885 | 9.769 | −1.883 |
| Resto de operadoras | 102 | TabPFN (a) | 11.151 | 11.883 | −732 |

Complementos (detalle en el CSV): en Punzado (40 pozos) gana TabPFN (a) con 8.267 m³, en Tapón disparo (182) TabICL (b) con 9.545 m³ y en Camisas y punzados (10) Random Forest (b) con 7.444 m³. **Todos los intervalos bootstrap incluyen el 0** y los grupos con menos de 30 pozos están marcados como inestables. Elegir el mejor de 12 candidatos en cada grupo es una comparación post-hoc: esto muestra dónde conviene investigar, no demuestra que un modelo sea mejor para ese tipo. Es el insumo de la etapa siguiente, donde el enrutador se decidirá solo con los pliegues 2021–2022.

### 7.4 Conclusión del diagnóstico

1. Con las variables públicas de diseño y ubicación, doce modelos de cuatro familias no superan de forma demostrable a una curva tipo por área.
2. La información que más probablemente explicaría la diferencia entre pozos, la geología medida, no es pública.
3. Las únicas aproximaciones públicas a esa información (el nivel de navegación de las trayectorias y las variables de vecinos) quedan como **trabajo futuro**. Es la línea más directa para continuar este TFI.
4. En el informe, esto se declara como la **limitación principal** del trabajo y como la explicación más probable de los resultados.

## 8. Configuración final para la prueba

Queda fijada en `config/08_modelo_final.json` (SHA-256 `c13a7173550e0225fce4d3403dcd333f31466fa2428dbb1ed2d1e5c19173aeb0`, también en `08_modelo_final.sha256`; versión corregida el 20/11/2026, antes de abrir la prueba: ver la nota al final de esta sección):

| Elemento | Valor fijado |
|---|---|
| Modelo elegido | Referencia por área, forma (a): mediana de Q12 de los pozos del área; si el área tiene menos de 5 pozos, la mediana de todos |
| Entrenamiento para la prueba | 2016–2023 (entrenamiento + validación, 987 pozos) |
| Evaluación | 2024–2025, **una sola vez** |
| Métricas | MAE (principal), error absoluto mediano, error relativo mediano, sesgo medio y R², en total y por año |
| Subconjuntos | 2024, 2025, rama > 3143 m, YPF, resto, banderas de arranque irregular y de mes imputado |
| Bootstrap | 2000 réplicas por PAD, `default_rng(2026)` |
| Modelos de la prueba | principal: referencia por área (a); secundario: TabPFN (a) (decisión con el tutor, §13) |
| Resultado principal (P1) | MAE(candidato) − MAE(referencia (a)) para cada candidato, con IC 95 % bootstrap por PAD |
| Candidatos a informar | los doce, con los hiperparámetros de la §2 y cinco semillas donde corresponde (diseño §10, paso 5): **no cambian la elección** |
| Comando | `python src/09_prueba.py --config config/08_modelo_final.json` (el script se escribe en la etapa 9 y solo lee esta configuración) |

**Qué responde la prueba con este resultado.** Como el elegido es la propia referencia, la diferencia del §10, paso 3 (elegido frente a referencia (a)) es cero por construcción. P1 se responde entonces con la diferencia de **cada candidato** frente a la referencia en 2024–2025, con su intervalo bootstrap, informada como resultado descriptivo, y P2 con las formas (a) y (b) en ramas largas. Ninguno de esos resultados puede cambiar la elección [S]. Confirmado con el tutor el 19/11/2026 (§13).

**Nota de corrección (20/11/2026, antes de abrir la prueba).** La primera versión de la configuración (SHA-256 `6e4e24d4…`) escribía como resultado principal «MAE(referencia (a)) − MAE(referencia (a))», que da 0 por construcción: el script usaba la fórmula «elegido frente a referencia» sin prever que el elegido fuera la propia referencia. Se corrigió el campo `resultado_principal` para que diga lo que explica el párrafo anterior y se agregaron `modelo_principal` y `modelo_secundario` con la decisión del §13. No cambia el modelo elegido, los candidatos, los hiperparámetros, las métricas ni el bootstrap. `src/08_seleccion.py` se ajustó para producir los mismos campos si se vuelve a correr (la fecha del archivo cambiaría, y con ella la huella).

## 9. Condición para avanzar

Quedan fijados variables, modelos, hiperparámetros, formas del objetivo y métricas, y la configuración tiene su huella SHA-256. Desde aquí no se cambian: cualquier cambio en las etapas 2 a 8 después de abrir la prueba es una desviación del protocolo y se declara.

## 10. Relación con la Diplomatura

| Concepto | Dónde aparece |
|---|---|
| Valor de la información, decisión sin modelo como referencia (M4) | §4: ningún modelo agrega valor demostrable frente a la curva tipo |
| Error de prueba como variable aleatoria (M4, Parte 3) | §4: bootstrap por PAD y cinco semillas |
| Error irreducible, variables que faltan (M4, Parte 1) | §4 y §7: doce modelos distintos en la misma banda; la geología por pozo no es pública |
| Flexibilidad frente a interpretabilidad (M4, Parte 1) | §5: la forma (b) ayuda a los rígidos (referencia, Ridge) y no a los flexibles |
| Árboles y extrapolación (M4, Partes 4 y 5) | §5 y F14: techo de los árboles, que los *transformers* no tienen |
| Deep learning (M5) | §2 y adenda 03: modelos fundacionales preentrenados, no entrenados con nuestros pozos |
| Sesgos (M2) | §6: todos aciertan mejor en YPF |
| *Distributional shift* (M2) | §3: todos los modelos de aprendizaje sobrestiman 2023 |

## 11. Pendientes para las etapas siguientes

- **Etapa 9:** escribir `src/09_prueba.py`, que lea `config/08_modelo_final.json`, reentrene los doce candidatos con 2016–2023 (TabPFN, TabICL, Random Forest y LightGBM en Colab) y evalúe 2024–2025 una sola vez. P1 se presenta como la diferencia de cada candidato frente a la referencia (a), con TabPFN (a) destacado como secundario (§8 y §13).
- **Etapa 10:** P2 en los 9 pozos de prueba con rama > 4477 m; la sobrestimación de todos los modelos en 2023; el error por operadora; por qué los *transformers* mejoran el resto de las operadoras.
- **Etapa 11:** el prototipo y el chatbot usan la referencia (a), que se calcula con una tabla de medianas por área. Se puede mostrar además la estimación de un modelo de aprendizaje como información complementaria, aclarando que no le gana a la referencia.
- **Trabajo futuro (informe):** incorporar el nivel de navegación de las trayectorias de pozo y las variables de vecinos (§7.2–7.3), cuya cobertura y señal se midieron pero no se incorporaron. El pedido del tutor de enrutar pozos a distintos modelos se trata en una adenda separada, con la regla decidida solo con los pliegues 2021–2022 y la prueba 2024–2025 cerrada.
- **Informe:** declarar como limitación principal la falta de geología por pozo (§7); declarar las adendas 01, 02 y 03; que la adenda 03 se escribió después de ver la validación de los ocho candidatos y que no cambió la elección; las comparaciones múltiples sin corregir; la atribución que pide la licencia de TabPFN; y la justificación del M5.

## 12. Archivos de la etapa

- Código: `src/08_comun.py`, `08_referencia_ridge_b.py`, `08_random_forest_b.py`, `08_lightgbm_b.py`, `08_tabpfn.py`, `08_tabicl.py`, `08_seleccion.py`.
- Notebooks de Colab: `notebooks/08_formas_b_y_seleccion_colab.ipynb`, `08b_transformers_y_seleccion_colab.ipynb`, `08c_tabpfn_colab.ipynb`, `08d_tabicl_colab.ipynb`; zips en `colab/etapa8_colab.zip`, `etapa8b_colab.zip` y resultados `colab/resultados_etapa8_colab.zip`, `resultados_etapa8_tabpfn.zip`, `resultados_etapa8_tabicl.zip`.
- Resultados: `resultados/validacion/08_validacion_candidatos.csv` (tabla de los doce candidatos), `08_regla_seleccion.csv`, `08_regla_seleccion_ocho_originales.csv`, `08_bootstrap_vs_referencia.csv`, `08_p2_forma_b_vs_a.csv`, `08_validacion_subconjuntos.csv`, `08_curva_rama_formas.csv`, `08_seleccion_resumen.json`, gráficos `08_*.png` y los archivos de cada modelo (`referencia_b*`, `ridge_b*`, `random_forest_b*`, `lightgbm_b*`, `tabpfn_*`, `tabicl_*`).
- Verificación: `resultados/verificacion/08_rf_b_entorno_claude/`.
- Diagnóstico de heterogeneidad: `resultados/router/diagnostico_grupos.csv` y `diagnostico_grupos_detalle.csv` (§7.3).
- Configuración: `config/08_modelo_final.json` y `.sha256`.
- Figura de defensa: `informe/figuras/F14_forma_por_metro.png` / `.svg`.
- Adenda: `documentacion/03_diseno_congelado_adenda_03.md` y su PDF `entregas/03e_adenda_03_diseno_congelado.pdf`.

## 13. Decisión con el tutor (19/11/2026)

De aquí en adelante el trabajo se hace con **dos modelos**: la **referencia por área (a)** como modelo principal (responde P1 en la etapa 9) y **TabPFN (a)** como modelo secundario, que se informa con su intervalo bootstrap sin cambiar la elección. La elección fijada en `config/08_modelo_final.json` no cambia. El 20/11/2026 la configuración sumó los campos `modelo_principal` y `modelo_secundario`, que registran esta decisión, junto con la corrección del resultado principal (§8); por eso su huella cambió.
