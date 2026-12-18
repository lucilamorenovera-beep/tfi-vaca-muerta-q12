# Propuesta inicial del Trabajo Final Integrador

**Universidad Nacional de Cuyo — Facultad de Ingeniería**
**Diplomatura de Posgrado en Inteligencia Artificial**
**Estudiante responsable:** Lucila Moreno
**Tutor propuesto:** Reynier Leyva La O
**Fecha:** noviembre de 2026

> **Declaración de uso de IA generativa (consigna §8).** Este documento y el diagrama de flujo fueron generados con IA generativa (Claude, Anthropic) a partir de la propuesta de diagnóstico y del plan de trabajo del TFI. Su finalidad es servir de base al diseño y a la introducción del informe. La estudiante es responsable de revisar su exactitud y pertinencia. Las cifras de datos son preliminares y se reemplazan con la auditoría de la etapa 2. El informe final lo redacta la estudiante.

---

## 1. Título tentativo

Estimación de la producción de petróleo del primer año de pozos horizontales nuevos de Vaca Muerta con aprendizaje automático y evaluación temporal.

## 2. Problema

Antes de que un pozo horizontal nuevo empiece a producir, quien planifica el desarrollo necesita estimar cuánto petróleo va a producir. En pozos no convencionales, un indicador habitual es la producción acumulada de los primeros doce meses. En este trabajo se la llama **Q12** y se mide en m³.

Hoy esa estimación suele hacerse con **curvas tipo**: perfiles de producción representativos de un grupo de pozos de una misma zona o campaña. Una curva tipo por zona asigna el mismo valor esperado a pozos con diseños distintos. No tiene en cuenta la longitud del tramo horizontal, la cantidad de etapas de fractura ni la arena utilizada, y esos diseños cambian año a año.

El problema es estimar el Q12 de un pozo nuevo usando solo la información disponible al terminarlo: ubicación, área, operadora y diseño de fractura. También interesa saber qué tan confiable es esa estimación cuando se aplica a pozos **posteriores** a los usados para construirla, que es la situación real en la que se usaría.

## 3. Contexto de aplicación

La Formación Vaca Muerta, en la Cuenca Neuquina, es el principal desarrollo no convencional de petróleo de la Argentina. Cada año se ponen en producción cientos de pozos nuevos. Según conteos preliminares, 325 pozos de petróleo con primera producción en 2025 ya tienen doce meses de producción completos.

Los pozos se perforan en vertical hasta la formación y después siguen en horizontal dentro de ella. Ese tramo horizontal se llama **rama** y es el que atraviesa la roca productora. La rama se estimula con **fractura hidráulica por etapas**: tramo por tramo, se inyecta agua a alta presión para abrir fisuras en la roca. Junto con el agua se inyecta **arena como agente de sostén**, que mantiene abiertas las fisuras para que el petróleo pueda fluir hacia el pozo.

La Secretaría de Energía de la Nación publica como datos abiertos la producción mensual y los datos de fractura de cada pozo. Las operadoras los declaran por obligación regulatoria. El trabajo usa exclusivamente esas fuentes públicas y no incluye datos confidenciales de ninguna organización.

## 4. Justificación

**Relevancia económica.** En los pozos no convencionales la tasa de declinación inicial es pronunciada y la mayor parte de la producción se concentra en los primeros meses de vida del pozo (Fernández Gazzaniga, 2026, p. 24). La producción acumulada a 365 días se usa para comparar la productividad de distintas campañas de pozos en Vaca Muerta (Gilardone et al., 2021).

**Cambio tecnológico.** Según conteos preliminares, entre 2016 y 2023 la longitud mediana de la rama, la cantidad de etapas y la arena por pozo crecieron casi todos los años. En cambio, la mediana de Q12 se mantuvo cerca de 38.000–40.000 m³ desde 2021, y la producción por metro de rama viene bajando desde 2019. Si un método no considera el diseño de cada pozo, o si se lo evalúa mezclando años, puede dar una imagen demasiado optimista de lo que va a pasar con los pozos nuevos.

**Antecedentes.** La tesis de Fernández Gazzaniga (2026) estudia un problema parecido para pozos de **gas** de Vaca Muerta, con las mismas fuentes públicas. Su evaluación principal usa una partición estratificada que distribuye los pozos de prueba a lo largo de todos los años, con la que el mejor modelo alcanza un R² de 0,754. En un experimento complementario, con los pozos que empezaron a producir desde 2023 como conjunto de prueba (129 pozos, el 20 % más reciente), el R² baja a 0,254 y la referencia por área cae a −0,034. La autora interpreta ese resultado como un problema de extrapolación temporal y mantiene la partición estratificada (Fernández Gazzaniga, 2026, pp. 3 y 64). Para **petróleo**, Ochoa et al. (Equinor y UT Austin, 2022) analizan la producción acumulada de petróleo de los primeros 12 meses en unos 730 pozos horizontales de Vaca Muerta con rama mayor que 500 m (en otra sección del trabajo se mencionan unos 760). Combinan la producción pública del Capítulo IV con datos petrofísicos propios de la operadora, se limitan a un intervalo de la formación (Cocina) y validan con validación cruzada (N particiones y dejando uno afuera) y una partición espacial de pozos de prueba. Su objetivo es comparar escenarios de terminación y su plazo de recupero, no medir el error en pozos futuros (Ochoa et al., 2022, pp. 305, 311 y 313–314). No se encontró un trabajo público para pozos de petróleo que use solo datos abiertos y tome la evaluación temporal como resultado principal.

**Destinatarios.** La solución está pensada, en primer lugar, para quien planifica el desarrollo en una operadora (ingeniería de reservorios o planificación). En Vaca Muerta, la evaluación de pozos se apoya en pozos tipo por campaña: Gilardone et al. (2021) agrupan 397 pozos horizontales de 2014–2020 por campaña de perforación, construyen un pozo tipo estadístico para cada una a partir del caudal pico y la acumulada a 365 días, y lo usan para evaluar la economía de los pozos. Ochoa et al. (2022) señalan como ventaja de los modelos de aprendizaje automático pasar de una curva tipo por área a un pronóstico para cada pozo del plan de desarrollo. Un segundo destinatario posible es quien proyecta producción en el sector público, como la Secretaría de Energía o la autoridad provincial.

## 5. Objetivo general

Desarrollar y evaluar modelos de aprendizaje automático que estimen el Q12 de pozos horizontales nuevos de petróleo de Vaca Muerta a partir de su ubicación y su diseño de fractura. Los modelos se comparan con una curva tipo simple por área y se prueban en pozos posteriores a los utilizados para entrenarlos.

## 6. Objetivos específicos

1. **Construir y auditar la base de datos.** Armar una tabla con una fila por pozo, sus variables de diseño y su Q12, a partir de las fuentes públicas. Cada problema de calidad tiene que tener una regla escrita antes de modelar.
   *Verificación:* documento de auditoría y conteo de pozos por año.
2. **Comparar modelos con partición temporal.** Medir cuánto reducen el error Ridge, Random Forest y LightGBM frente a la mediana de Q12 por área, entrenando con pozos 2016–2022, validando con pozos 2023 y probando una sola vez con pozos 2024–2025.
   *Verificación:* tablas de métricas de validación y de prueba, con el intervalo de confianza de la diferencia frente a la referencia.
3. **Evaluar la extrapolación a ramas largas.** Determinar si predecir la producción por metro de rama, y después multiplicarla por la longitud, reduce el error en pozos con ramas más largas que el percentil 95 del entrenamiento.
   *Verificación:* comparación de errores en ese subconjunto, en validación y en prueba.
4. **Analizar los errores.** Identificar en qué pozos falla el modelo final, según año, operadora (YPF frente al resto) y longitud de rama.
   *Verificación:* gráficos y tablas con su interpretación.
5. **Desarrollar un prototipo.** Entregar un script que reciba el diseño de un pozo y devuelva el Q12 estimado por el modelo final y por la referencia.
   *Verificación:* otra persona puede ejecutarlo siguiendo las instrucciones.

Si el tiempo lo permite, se medirá además cuánto mejora reentrenar el modelo cada año con los pozos que ya completaron sus doce meses.

## 7. Propuesta de solución

El problema se plantea como una **regresión supervisada**: para cada pozo, las entradas son las variables conocidas al terminarlo y la salida es su Q12. Se comparan varios modelos de aprendizaje automático con una referencia sin aprendizaje automático, que representa de forma simplificada la práctica de las curvas tipo.

### 7.1 Población

Pozos horizontales de petróleo de Vaca Muerta (rama mayor que cero), con primera producción entre 2016 y 2025, doce meses completos de producción y registro de fractura. La auditoría de datos define las reglas exactas de inclusión.

### 7.2 Variable objetivo

Q12, en m³: el petróleo acumulado en los primeros doce meses desde el primer mes con producción. Los modelos se entrenan con el logaritmo de Q12, porque se espera una distribución asimétrica, y las predicciones se vuelven a m³ para evaluarlas.

### 7.3 Variables

**Permitidas.** Solo información conocida al terminar el pozo:
- coordenadas, área y operadora;
- longitud de rama, cantidad de etapas, arena total, agua, presión máxima, potencia y tipo de terminación;
- intensidades por metro de rama (arena, etapas y agua);
- año.

**Excluidas.** Cualquier dato de producción o de estado posterior a la terminación, como sistema de extracción, días efectivos de producción, estado del pozo o agua producida. Usarlas sería una **fuga de información**: el modelo aprendería de datos que no existen en el momento de la predicción. Si en algún momento se usa información de pozos vecinos, solo cuentan los que completaron sus doce meses antes de la fecha del pozo que se predice.

### 7.4 Modelos candidatos

Cada modelo se prueba con dos formas de la variable objetivo: **(a)** Q12 directo y **(b)** Q12 por metro de rama, multiplicado después por la longitud del pozo.

| Modelo | Descripción | Motivo de inclusión |
|---|---|---|
| Referencia por área | Mediana de Q12 (o de Q12 por metro) de los pozos de entrenamiento del área | Aproxima una curva tipo simple. Es el piso que cualquier modelo tiene que superar |
| Ridge | Regresión lineal con regularización | Es simple e interpretable, y extrapola fuera del rango de entrenamiento |
| Random Forest | Promedio de muchos árboles de decisión entrenados sobre muestras distintas | Captura relaciones no lineales. No extrapola fuera del rango observado |
| LightGBM | Árboles construidos en secuencia, donde cada uno corrige los errores de los anteriores (*boosting*) | Suele tener alto desempeño en datos tabulares. Tampoco extrapola |

### 7.5 Partición temporal

Los pozos se separan según el año de su primera producción:

| Conjunto | Años | Pozos (aprox., preliminar) | Uso |
|---|---|---|---|
| Entrenamiento | 2016–2022 | 734 | Ajustar los modelos |
| Validación | 2023 | 217 | Comparar modelos y elegir el final |
| Prueba | 2024–2025 | 599 | Evaluación final, una sola vez |

La cohorte 2025 incluye solo los pozos con doce meses completos. La producción de los pozos 2024–2025 no se mira hasta la evaluación final.

Se elige una partición temporal y no una aleatoria porque, en la práctica, el modelo se usaría para pozos que todavía no existen. Una partición aleatoria mezcla pozos de todos los años en entrenamiento y prueba. Así el modelo puede apoyarse en pozos contemporáneos o posteriores al que predice, y el error queda subestimado.

### 7.6 Métricas

- Error absoluto medio (MAE) en m³ y error absoluto mediano.
- Error relativo mediano.
- Sesgo medio (predicción menos valor observado), en total y por año.
- R², como métrica secundaria.

Para comparar cada modelo con la referencia se calcula un intervalo de confianza por **bootstrap por PAD**. Un PAD es la locación desde la que se perforan varios pozos vecinos. Como esos pozos están correlacionados entre sí, en el remuestreo se toman juntos.

### 7.7 Regla de selección

La regla se fija antes de entrenar. Se elige el modelo, con la forma de objetivo correspondiente, que tenga el menor MAE en la validación 2023. Si la diferencia con un modelo más simple no es significativa según el intervalo bootstrap, se elige el más simple. Si la referencia por área resulta mejor que los modelos de aprendizaje automático, ese también es un resultado válido y se informa.

### 7.8 Evaluación final

El modelo seleccionado se reentrena con los pozos 2016–2023 y se evalúa **una única vez** en los pozos 2024–2025, comparándolo con la referencia. Los resultados de esta prueba no se usan para ajustar variables, modelos ni hiperparámetros.

### 7.9 Prototipo

Un script que recibe las variables de diseño de un pozo y devuelve su Q12 estimado, tanto por el modelo final como por la referencia por área.

### 7.10 Flujo de trabajo

El diagrama del flujo completo está en `00_diagrama_flujo.png`:

datos públicos → auditoría → tabla pozo × variables → partición por año → modelos candidatos → selección en validación → prueba única → análisis de errores → prototipo → informe.

## 8. Técnicas y herramientas previstas

- **Lenguaje y manejo de datos:** Python y pandas, para leer las fuentes, unir producción y fractura y calcular Q12.
- **Modelado:** *pipelines* de scikit-learn, para que la imputación de faltantes, la estandarización y la codificación de variables categóricas se ajusten solo con los datos de entrenamiento. Modelos Ridge, Random Forest y LightGBM.
- **Hiperparámetros:** pocas configuraciones, definidas por escrito antes de probarlas y elegidas con años internos del entrenamiento (por ejemplo, 2021 y 2022).
- **Evaluación:** MAE, error relativo, sesgo, R² y bootstrap por PAD.
- **Interpretación:** importancia por permutación, que mide cuánto empeora el error del modelo al desordenar los valores de una variable.
- **Reproducibilidad:** semillas fijas, registro de versiones de las bibliotecas y huella SHA-256 de los archivos descargados.

**Justificación de las técnicas.** La relación entre diseño, ubicación y producción no es lineal y cambia con el tiempo. Hay más de mil pozos disponibles, suficientes para aprender de los datos y comparar con una regla simple. Se combina un modelo lineal, que puede extrapolar, con modelos de árboles, que no extrapolan. Esa combinación es importante porque una parte considerable de los pozos de prueba tiene diseños más grandes que los del entrenamiento: según conteos preliminares, el 36 % tiene ramas más largas que el percentil 95 del entrenamiento.

## 9. Datos: procedencia, acceso y uso

| Aspecto | Descripción |
|---|---|
| Fuentes | Secretaría de Energía de la Nación, portal `datos.energia.gob.ar`: «Producción de pozos de gas y petróleo no convencional» (datos mensuales por pozo) y «Datos de fractura de pozos (Adjunto IV)» |
| Licencia y acceso | Datos abiertos con licencia CC BY 4.0, de acceso libre con cita de la fuente |
| Formato | CSV |
| Volumen aproximado | Producción: unas 431.000 filas pozo-mes de 5164 pozos (2006–2026). Fractura de Vaca Muerta: unos 3150 registros. Población estimada: unos 1550 pozos horizontales de petróleo desde 2016. Cifras preliminares, a confirmar en la auditoría |
| Calidad conocida | Pozos con más de un registro de fractura, una fecha de fractura futura, meses con más de 31 días de producción efectiva y pozos anteriores a 2016 con rama igual a cero (verticales o exploratorios, que pertenecen a otra población) |
| Concentración | Una operadora (YPF) aporta cerca de dos tercios de los pozos horizontales desde 2016 |
| Tratamiento previsto | Filtrado de la población, regla para registros de fractura duplicados, reglas de plausibilidad para las variables de diseño, cálculo de Q12 y partición temporal. Todas las reglas se escriben en la auditoría antes de modelar |
| Privacidad y confidencialidad | No hay datos personales. Son declaraciones de empresas publicadas por obligación regulatoria. Las operadoras pueden rectificarlas |

**Aporte respecto de trabajos previos.** El antecedente más cercano es la tesis de Fernández Gazzaniga (2026), que predice el Q12 de pozos de gas con las mismas fuentes y una evaluación principal que mezcla años. Este trabajo se diferencia en tres puntos:
1. estudia pozos de **petróleo**, con una población de pozos horizontales unas 2,4 veces mayor, y solo con datos abiertos (a diferencia de Ochoa et al., que usan datos petrofísicos propios de Equinor);
2. toma la **evaluación temporal** como resultado principal, porque corresponde al uso real de planificar pozos que todavía no existen;
3. analiza de forma explícita qué pasa cuando los pozos nuevos tienen **ramas más largas** que las del entrenamiento.

En síntesis: Fernández Gazzaniga (2026) estudia pozos de gas, elige una partición que mezcla años y trata el desempeño en pozos posteriores al entrenamiento como un problema de extrapolación; este trabajo estudia pozos de petróleo y toma justamente ese escenario como evaluación principal, porque es el que enfrenta quien tiene que estimar la producción de pozos que todavía no se perforaron.

## 10. Resultados esperados

| Producto | Objetivo específico |
|---|---|
| Base de pozos auditada, con documento de reglas y conteos | 1 |
| Tabla comparativa de cuatro modelos y dos formas de objetivo, en validación y en una única prueba temporal, con intervalos de confianza | 2 y 3 |
| Análisis de errores por año, operadora y longitud de rama, con interpretación | 3 y 4 |
| Prototipo ejecutable de estimación de Q12 | 5 |
| Informe final, con el código y el diseño experimental como anexos | Todos |

Es posible que los modelos superen apenas a la referencia por área en los pozos futuros. Ese resultado se acepta de antemano como válido y, si ocurre, se analizarán sus causas.

## 11. Cronograma

La entrega es el jueves 17/12/2026. Después de la propuesta inicial (9 al 11/11) se planifican seis bloques de seis días corridos.

| Bloque | Fechas | Actividades | Producto |
|---|---|---|---|
| 0 | 9–11/11 | Propuesta inicial y diseño general | Este documento y el diagrama de flujo |
| 1 | 12–17/11 | Descarga y comprensión de las fuentes, auditoría de datos, diseño experimental | Diccionario de datos, auditoría y diseño congelado |
| 2 | 18–23/11 | Tabla de pozos, referencia por área y modelo Ridge | Tabla de pozos y primera comparación en validación |
| 3 | 24–29/11 | Random Forest, LightGBM, objetivo por metro de rama y selección del modelo | Tabla de validación y modelo elegido |
| 4 | 30/11–5/12 | Prueba única 2024–2025 y análisis de errores | Métricas finales y gráficos |
| 5 | 6–11/12 | Prototipo y borrador del informe | Prototipo y borrador |
| 6 | 12–16/12 | Revisión final y preparación de la defensa | Informe, presentación y código |

Si falta tiempo, lo primero que se deja afuera es el análisis de reentrenamiento anual. Se conservan la auditoría, el diseño congelado, la referencia, Ridge, LightGBM, la prueba única y el análisis por longitud de rama.

## 12. Tutor propuesto

Reynier Leyva La O, docente del cuerpo académico de la Diplomatura de Posgrado en Inteligencia Artificial (Facultad de Ingeniería, UNCuyo).

---

## Anexo A. Correspondencia con los criterios de evaluación

| Criterio | Cómo lo aborda la propuesta |
|---|---|
| Definición del problema | Problema concreto (estimar Q12 antes de que el pozo produzca), destinatarios identificados y práctica actual aproximada por una curva tipo (secciones 2 a 4) |
| Objetivos | Cinco objetivos específicos, cada uno con su forma de verificación (sección 6) |
| Fundamentación | Antecedente directo y trabajos sobre Vaca Muerta, fuga de información y validación temporal (sección 4 y Anexo B) |
| Aplicación de IA | Regresión supervisada, justificada por la no linealidad, el volumen de datos y el problema de extrapolación (secciones 7 y 8) |
| Datos | Fuente oficial abierta, auditoría con reglas escritas antes de modelar y partición temporal (sección 9) |
| Desarrollo | *Pipelines* reproducibles y prototipo ejecutable (secciones 7 y 8) |
| Evaluación | Métricas en m³, sesgo por año, referencia explícita, regla de selección previa y prueba única (sección 7) |
| Resultados | Interpretación por año, operadora y longitud de rama (objetivo 4) |
| Ética y seguridad | Anexo C |
| Innovación y aporte | Pozos de petróleo, evaluación temporal como resultado principal y análisis de extrapolación (sección 9) |
| Conclusiones | Solo sobre lo medido, sin afirmaciones sobre optimización de diseños ni ahorros |
| Documentación | Bitácora, diseño congelado y auditoría como anexos del informe |

**Modalidad:** análisis y explotación de datos para predicción (§3.3 de la consigna), con un prototipo (§3.1).

**Integración con los módulos de la Diplomatura (§5 de la consigna).**

| Módulo | Uso en el TFI |
|---|---|
| M1. Introducción a la IA | IA estrecha aplicada a un problema concreto; el modelo apoya el criterio de quien planifica, no lo reemplaza |
| M2. Seguridad y ética | Sesgo por operadora dominante, calidad de los datos declarados, cambio de contexto (*distributional shift*) entre años y supervisión humana (Anexo C) |
| M3. Minería de datos | Proceso KDD y ETL: selección, limpieza, integración de producción y fractura, y transformación (etapas 1 a 4) |
| M4. Fundamentos de machine learning | Regresión supervisada; candidatos elegidos por flexibilidad frente a interpretabilidad (Ridge, Random Forest, boosting); regularización, sesgo-varianza, conjunto de validación y selección de modelos; valor de la información medido contra una decisión sin modelo (la referencia por área) |

Diferencias con lo visto en clase, que se justifican en el informe: la partición es por año y no aleatoria (pozos futuros), la métrica principal es MAE y no MSE (robustez y lectura en m³), LightGBM se presenta como una implementación de *boosting*, y no se usa *deep learning* porque los datos son una tabla de unos 1500 pozos.

## Anexo B. Referencias iniciales

- Attanasi, E., Freeman, P. y Coburn, T. (2020). Comparison of machine learning approaches used to identify the drivers of Bakken oil well productivity. *Statistical Analysis and Data Mining*. https://doi.org/10.1002/sam.11487
- Delgado, D., Kosa, C. y Zannitto, P. (2023). Using machine learning and data analytics to improve type curve generation and optimize field development planning in Argentina's Vaca Muerta Formation. En *Latin America Unconventional Resources Technology Conference* (URTeC). https://doi.org/10.15530/urtec-2023-3951258
- Fernández Gazzaniga, A. (2026). *Predicción de productividad inicial en pozos de shale gas de Vaca Muerta mediante machine learning*. Tesis de maestría, Universidad Torcuato Di Tella. https://repositorio.utdt.edu/handle/20.500.13098/14415
- Gilardone, C., Canel, C., Albuquerque, L., Ruiz Benitez, M. I. y Cabello, A. (2021). Vaca Muerta's productivity and economic performance: 7 years in review. *SPE Annual Technical Conference and Exhibition*. https://doi.org/10.2118/206344-MS
- Ochoa, J., Gardland, L. E., Hollund, K. U., Salazar, J. J., Pyrcz, M. y Zhang, H. (2022). Data analytics and machine learning workflows for optimization of unconventional assets. Case study: Neuquén Basin, Vaca Muerta Play. En *11º Congreso de Exploración y Desarrollo de Hidrocarburos, Simposio de Desarrollo de Vaca Muerta* (pp. 301–325). IAPG, Mendoza, 8 al 11 de noviembre de 2022. https://iapg.org.ar/conexplo/PENDRIVE/pdf/simposios/vaca/vacamuerta18.pdf
- Kapoor, S. y Narayanan, A. (2023). Leakage and the reproducibility crisis in machine-learning-based science. *Patterns*. https://doi.org/10.1016/j.patter.2023.100804
- Roberts, D. R., Bahn, V., Ciuti, S., Boyce, M. S., Elith, J., Guillera-Arroita, G., Hauenstein, S., Lahoz-Monfort, J. J., Schröder, B., Thuiller, W., Warton, D. I., Wintle, B. A., Hartig, F. y Dormann, C. F. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography*. https://doi.org/10.1111/ecog.02881
- Schuetter, J., Mishra, S., Zhong, M. y LaFollette, R. (2018). A data-analytics tutorial: Building predictive models for oil production in an unconventional shale reservoir. *SPE Journal*. https://doi.org/10.2118/189969-PA
- Secretaría de Energía de la Nación. «Producción de pozos de gas y petróleo no convencional» y «Datos de fractura de pozos (Adjunto IV)». `datos.energia.gob.ar`. Licencia CC BY 4.0.

Datos bibliográficos tomados de `refs.bib`. Faltan volumen, número y páginas en las referencias de revista; se completan en el informe final.

## Anexo C. Riesgos éticos y limitaciones previstas

- **Sesgo por operadora.** Una sola operadora aporta la mayoría de los pozos, así que el modelo puede reflejar sobre todo sus prácticas. Se informa el error por operadora.
- **Uso en decisiones económicas.** Las estimaciones pueden alimentar decisiones de inversión o proyecciones de regalías. Un error sistemático tiene costo, por lo que hace falta supervisión humana y reportar la incertidumbre.
- **Ambiente.** La arena por pozo casi se triplicó entre 2016 y 2025. Este trabajo no optimiza diseños de fractura y no debe usarse para justificar tratamientos con más arena y agua.
- **Calidad de los datos.** Los datos son declarados por las operadoras y pueden tener errores o rectificaciones.
- **Limitaciones.** No hay variables geológicas, así que se asume que la ubicación las representa. La cohorte 2025 está incompleta. Los resultados pueden no transferirse a pozos de gas ni a otras formaciones.
