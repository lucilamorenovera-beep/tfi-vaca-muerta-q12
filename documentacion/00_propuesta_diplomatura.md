<header id="title-block-header">
<h1 class="title">Propuesta inicial del Trabajo Final Integrador</h1>
</header>

<p class="datos"><strong>Universidad Nacional de Cuyo — Facultad de Ingeniería</strong><br>
<strong>Diplomatura de Posgrado en Inteligencia Artificial</strong><br>
<strong>Estudiante:</strong> Lucila Moreno<br>
<strong>Tutor:</strong> Reynier Leyva La O<br>
<strong>Fecha:</strong> noviembre de 2026</p>

## 1. Título tentativo

Estimación de la producción de petróleo del primer año de pozos horizontales nuevos de Vaca Muerta con aprendizaje automático y evaluación temporal, con un asistente conversacional de consulta.

## 2. Problema

Antes de que un pozo horizontal nuevo empiece a producir, quien planifica el desarrollo necesita estimar cuánto petróleo va a dar. En los pozos no convencionales, un indicador muy usado es la producción acumulada de los primeros doce meses, que en este trabajo se denomina **Q12** (en m³).

Hoy esa estimación suele apoyarse en **curvas tipo**: perfiles de producción representativos de los pozos de una misma zona o campaña. El problema es que una curva tipo por zona le asigna el mismo valor esperado a pozos con diseños muy distintos. No tiene en cuenta la longitud del tramo horizontal, la cantidad de etapas de fractura ni la arena utilizada, y esos diseños cambian año a año.

El trabajo se propone estimar el Q12 de un pozo nuevo usando solo la información disponible al terminarlo: ubicación, área, operadora y diseño de fractura. También busca determinar qué tan confiable es esa estimación cuando se aplica a pozos **posteriores** a los usados para construirla, que es la situación real en la que se usaría. Por último, pretende que esa información sea fácil de consultar para alguien que no programa, a través de un asistente conversacional.

## 3. Contexto de aplicación

La Formación Vaca Muerta, en la Cuenca Neuquina, es el principal desarrollo no convencional de petróleo de la Argentina. Cada año se ponen en producción cientos de pozos nuevos.

Estos pozos se perforan en vertical hasta la formación y después siguen en horizontal dentro de ella. Ese tramo horizontal se llama **rama** y es el que atraviesa la roca productora. La rama se estimula con **fractura hidráulica por etapas**: tramo por tramo, se inyecta agua a alta presión para abrir fisuras en la roca. Junto con el agua se bombea **arena como agente de sostén**, que mantiene abiertas esas fisuras para que el petróleo pueda llegar al pozo.

La Secretaría de Energía de la Nación publica como datos abiertos la producción mensual y los datos de fractura de cada pozo, que las operadoras declaran por obligación regulatoria. El trabajo va a usar solo esas fuentes públicas, sin datos confidenciales de ninguna organización.

## 4. Justificación

**Relevancia económica.** En los pozos no convencionales la declinación inicial es pronunciada y buena parte de la producción se concentra en los primeros meses (Fernández Gazzaniga, 2026, p. 24). La producción acumulada a 365 días se usa para comparar la productividad de distintas campañas de pozos en Vaca Muerta (Gilardone et al., 2021).

**Cambio tecnológico.** Una primera mirada a los datos muestra que entre 2016 y 2023 la longitud de la rama, la cantidad de etapas y la arena por pozo crecieron casi todos los años, mientras que el Q12 mediano se estancó desde 2021 y la producción por metro de rama empezó a bajar. Si un método no considera el diseño de cada pozo, o si se lo evalúa mezclando años, puede dar una imagen demasiado optimista de lo que va a pasar con los pozos nuevos.

**Antecedentes.** La tesis de Fernández Gazzaniga (2026) estudia un problema parecido para pozos de **gas** de Vaca Muerta, con las mismas fuentes públicas. Su evaluación principal mezcla pozos de todos los años y su mejor modelo llega a un R² de 0,754. Cuando entrena solo con pozos anteriores a 2023 y prueba con los más recientes, el R² cae a 0,254 y la referencia por área queda en −0,034. La autora lo interpreta como un problema de extrapolación y conserva como resultado principal la evaluación mezclada (pp. 3 y 64). El presente trabajo parte justamente de ese hallazgo: la predicción de pozos futuros va a ser la evaluación principal.

Para **petróleo**, Ochoa et al. (2022) analizan la producción acumulada de los primeros 12 meses en 730 pozos horizontales de Vaca Muerta (p. 305; el trabajo menciona unos 760 en la p. 317), pero combinan datos públicos con datos petrofísicos propios de la operadora, validan con validación cruzada y una partición espacial, y buscan comparar escenarios de terminación (pp. 305, 311 y 313–314). No se encontró un trabajo público para pozos de petróleo que use solo datos abiertos y tome la evaluación temporal como resultado principal.

**Destinatarios.** El destinatario principal es quien planifica el desarrollo en una operadora, en ingeniería de reservorios o planificación. Gilardone et al. (2021) evalúan los pozos de Vaca Muerta con un pozo tipo estadístico por campaña, y Ochoa et al. (2022) señalan como ventaja del aprendizaje automático pasar de una curva tipo por área a un pronóstico por pozo. Un segundo destinatario posible es quien proyecta producción en el sector público.

## 5. Objetivo general

Desarrollar y evaluar modelos de aprendizaje automático que estimen el Q12 de pozos horizontales nuevos de petróleo de Vaca Muerta a partir de su ubicación y su diseño de fractura, comparándolos con una curva tipo simple por área y probándolos en pozos posteriores a los usados para entrenarlos, y poner sus resultados a disposición mediante un asistente conversacional.

## 6. Objetivos específicos

<ol>
<li><strong>Construir y auditar la base de datos.</strong> Armar una tabla con una fila por pozo, sus variables de diseño y su Q12, con una regla escrita para cada problema de calidad antes de modelar.<br>
<em>Verificación:</em> documento de auditoría y conteo de pozos por año.</li>
<li><strong>Comparar modelos con partición temporal.</strong> Medir cuánto reducen el error Ridge, Random Forest y LightGBM frente a la mediana de Q12 por área, entrenando con pozos 2016–2022, validando con 2023 y probando una sola vez con 2024–2025.<br>
<em>Verificación:</em> tablas de métricas de validación y de prueba, con el intervalo de confianza de la diferencia frente a la referencia.</li>
<li><strong>Evaluar la extrapolación a ramas largas.</strong> Determinar si predecir la producción por metro de rama, y después multiplicarla por la longitud, reduce el error en los pozos con ramas más largas que el percentil 95 del entrenamiento.<br>
<em>Verificación:</em> comparación de errores en ese subconjunto.</li>
<li><strong>Analizar los errores.</strong> Identificar en qué pozos falla el modelo final, según año, operadora (YPF frente al resto) y longitud de rama.<br>
<em>Verificación:</em> gráficos y tablas con su interpretación.</li>
<li><strong>Desarrollar un prototipo de estimación.</strong> Un script que reciba el diseño de un pozo y devuelva el Q12 estimado por el modelo final y por la referencia.<br>
<em>Verificación:</em> otra persona puede ejecutarlo siguiendo las instrucciones.</li>
<li><strong>Desarrollar un asistente conversacional por Telegram.</strong> Un chatbot que responda preguntas sobre los pozos, el trabajo y sus resultados, y que entregue la estimación de Q12 de un pozo usando el prototipo.<br>
<em>Verificación:</em> un conjunto de preguntas de prueba, preparado antes de usarlo, en el que se revisa que cada respuesta coincida con los datos y con el modelo.</li>
</ol>

Si el tiempo lo permite, se medirá además cuánto mejora reentrenar el modelo cada año con los pozos que ya completaron sus doce meses.

## 7. Propuesta de solución

El problema se plantea como una **regresión supervisada**: para cada pozo, las entradas son las variables conocidas al terminarlo y la salida es su Q12. Se compararán varios modelos de aprendizaje automático con una referencia sin aprendizaje automático, que representa de forma simplificada la práctica de las curvas tipo. Sobre el modelo elegido se construirá un asistente conversacional para consultar los resultados.

### 7.1 Población

Pozos horizontales de petróleo de Vaca Muerta (rama mayor que cero), con primera producción entre 2016 y 2025, doce meses completos de producción y registro de fractura. Las reglas exactas de inclusión van a salir de la auditoría de datos.

### 7.2 Variable objetivo

Q12, en m³: el petróleo acumulado en los primeros doce meses desde el primer mes con producción. Como se espera una distribución asimétrica, se entrenará con el logaritmo de Q12 y se volverá a m³ para evaluar.

### 7.3 Variables

**Permitidas.** Solo lo que se conoce al terminar el pozo: coordenadas, área y operadora; longitud de rama, etapas, arena total, agua, presión máxima, potencia y tipo de terminación; intensidades por metro de rama (arena, etapas y agua), y año.

**Excluidas.** Cualquier dato de producción o de estado posterior a la terminación, como sistema de extracción, días efectivos, estado del pozo o agua producida. Usarlas sería una **fuga de información**: el modelo aprendería de datos que no existen en el momento de predecir. Si se usara información de pozos vecinos, solo contarían los que completaron sus doce meses antes de la fecha del pozo que se predice.

### 7.4 Modelos candidatos

Cada modelo se prueba con dos formas del objetivo: **(a)** Q12 directo y **(b)** Q12 por metro de rama, multiplicado después por la longitud.

| Modelo | Descripción | Por qué se incluye |
|---|---|---|
| Referencia por área | Mediana de Q12 (o de Q12 por metro) de los pozos de entrenamiento del área | Aproxima una curva tipo simple; es el piso a superar |
| Ridge | Regresión lineal con regularización | Simple, interpretable y capaz de extrapolar |
| Random Forest | Promedio de muchos árboles entrenados sobre muestras distintas | Captura relaciones no lineales; no extrapola |
| LightGBM | Árboles en secuencia, cada uno corrige al anterior (*boosting*) | Alto desempeño en datos tabulares; tampoco extrapola |

**Alternativa si los modelos planteados no alcanzan.** Si en la validación ningún candidato mejora a la referencia, se explorarán arquitecturas basadas en *transformers* para datos tabulares, como TabPFN, pensada para conjuntos chicos, o FT-Transformer. Se evaluarían con la misma partición y las mismas métricas.

### 7.5 Partición temporal

| Conjunto | Años | Pozos (aprox.) | Uso |
|---|---|---|---|
| Entrenamiento | 2016–2022 | 734 | Ajustar los modelos |
| Validación | 2023 | 217 | Comparar modelos y elegir el final |
| Prueba | 2024–2025 | 599 | Evaluación final, una sola vez |

Se elige una partición temporal y no aleatoria porque el modelo se usaría para pozos que todavía no existen. Una partición aleatoria mezcla años: el modelo puede apoyarse en pozos contemporáneos o posteriores al que predice, y el error queda subestimado. La producción de 2024–2025 no se mira hasta la evaluación final.

### 7.6 Métricas y regla de selección

La métrica principal es el **error absoluto medio (MAE)** en m³. Se la prefiere frente al RMSE porque es más robusta a los pozos extremos, se lee directamente en m³ y es coherente con entrenar en logaritmo, ya que la retransformación se acerca a la mediana. Como métricas complementarias se usan el error absoluto mediano, el error relativo mediano, el sesgo medio por año y el R².

Para comparar cada modelo con la referencia se calcula un intervalo de confianza por **bootstrap por PAD**. Un PAD es la locación desde la que se perforan varios pozos vecinos; como esos pozos están correlacionados, se sortean juntos.

La regla se fija antes de entrenar: gana el modelo con menor MAE en la validación 2023; si la diferencia con uno más simple no es significativa, se elige el más simple. Si la referencia resulta mejor, también es un resultado válido.

### 7.7 Prototipo y asistente conversacional

El **prototipo** recibe las variables de diseño de un pozo y devuelve su Q12 estimado por el modelo final y por la referencia.

El **asistente por Telegram** va a usar un modelo de lenguaje para responder preguntas sobre los pozos, el trabajo y sus resultados. Cuando el usuario pida una estimación, el asistente no la va a inventar: va a llamar al prototipo y devolver su resultado. Para limitar las alucinaciones, sus respuestas van a apoyarse solo en los datos auditados, la documentación del trabajo y las salidas del modelo, y va a aclarar cuándo no tiene la información.

### 7.8 Flujo de trabajo

datos públicos → auditoría → tabla pozo × variables → partición por año → modelos candidatos → selección en validación → prueba única → análisis de errores → prototipo → asistente por Telegram → informe.

<div class="salto"></div>

## 8. Técnicas y herramientas previstas

- **Datos:** Python y pandas, para leer las fuentes, unir producción y fractura y calcular Q12.
- **Modelado:** *pipelines* de scikit-learn, para que la imputación, la estandarización y la codificación de categorías se ajusten solo con entrenamiento; Ridge, Random Forest y LightGBM.
- **Hiperparámetros:** pocas configuraciones, escritas antes de probarlas y elegidas con años internos del entrenamiento (2021 y 2022).
- **Evaluación e interpretación:** MAE, error relativo, sesgo, R², bootstrap por PAD e importancia por permutación.
- **Cómputo:** Google Colab, para acelerar el entrenamiento y como entorno alternativo de ejecución.
- **Asistente:** un modelo de lenguaje integrado con la API de bots de Telegram, que llama al prototipo para las estimaciones.
- **Desarrollo y verificación:** agentes de programación (Claude y OpenCode con el modelo Hy4 Flash), coordinados con Herdr, para contrastar el código y los resultados entre dos modelos distintos.
- **Reproducibilidad:** semillas fijas, registro de versiones y huella SHA-256 de los archivos descargados.

**Justificación.** La relación entre diseño, ubicación y producción no es lineal y cambia con el tiempo, y hay más de mil pozos para aprender de los datos. Se combina un modelo lineal, que extrapola, con modelos de árboles, que no: una parte importante de los pozos de prueba tiene ramas más largas que casi todas las del entrenamiento (en una primera mirada, cerca del 36 % supera el percentil 95).

<div class="salto"></div>

## 9. Datos: procedencia, acceso y uso

| Aspecto | Descripción |
|---|---|
| Fuentes | Secretaría de Energía de la Nación, `datos.energia.gob.ar`: «Producción de pozos de gas y petróleo no convencional» y «Datos de fractura de pozos (Adjunto IV)» |
| Licencia y acceso | Datos abiertos, licencia CC BY 4.0 |
| Formato | CSV |
| Volumen aproximado | Producción: unas 431.000 filas pozo-mes de 5164 pozos (2006–2026). Población estimada: unos 1550 pozos horizontales de petróleo desde 2016 |
| Calidad conocida | Pozos con más de un registro de fractura, una fecha de fractura futura, meses con más de 31 días de producción y pozos anteriores a 2016 con rama cero |
| Concentración | YPF aporta cerca de dos tercios de los pozos horizontales desde 2016 |
| Tratamiento previsto | Filtrado de la población, reglas para duplicados y valores implausibles, cálculo de Q12 y partición temporal, todo escrito antes de modelar |
| Privacidad | No hay datos personales: son declaraciones de empresas, rectificables por las operadoras |

**Aporte.** Frente a Fernández Gazzaniga (2026), este trabajo estudia **petróleo** con unas 2,4 veces más pozos horizontales y solo datos abiertos; toma la **evaluación temporal** como resultado principal; analiza qué pasa con las **ramas más largas** que las del entrenamiento, y acerca los resultados a quien no programa mediante un asistente conversacional.

<div class="salto"></div>

## 10. Resultados esperados

| Producto | Objetivo |
|---|---|
| Base de pozos auditada, con reglas y conteos | 1 |
| Comparación de cuatro modelos y dos formas de objetivo, con intervalos de confianza | 2 y 3 |
| Análisis de errores por año, operadora y longitud de rama | 3 y 4 |
| Prototipo ejecutable de estimación de Q12 | 5 |
| Asistente por Telegram, con su conjunto de preguntas de prueba | 6 |
| Informe final, con código y diseño experimental como anexos | Todos |

Es posible que los modelos superen apenas a la referencia en los pozos futuros. Ese resultado se acepta de antemano como válido y, si ocurre, se analizarán sus causas.

## 11. Cronograma

La entrega es el jueves 17/12/2026.

<table class="crono">
<thead><tr><th>Etapa</th><th>Fechas</th><th>Actividades</th></tr></thead>
<tbody>
<tr><td>0</td><td>9–11/11</td><td>Propuesta inicial y diseño general</td></tr>
<tr><td>1</td><td rowspan="3">12–17/11</td><td>Descarga y comprensión de las fuentes</td></tr>
<tr><td>2</td><td>Auditoría de los datos</td></tr>
<tr><td>3</td><td>Diseño experimental congelado</td></tr>
<tr><td>4</td><td rowspan="3">18–23/11</td><td>Tabla pozo × variables</td></tr>
<tr><td>5</td><td>Referencia por área</td></tr>
<tr><td>6</td><td>Ridge y evaluación en validación</td></tr>
<tr><td>7</td><td rowspan="2">24–29/11</td><td>Random Forest y LightGBM</td></tr>
<tr><td>8</td><td>Objetivo por metro de rama y selección del modelo final</td></tr>
<tr><td>9</td><td rowspan="2">30/11–5/12</td><td>Prueba única 2024–2025</td></tr>
<tr><td>10</td><td>Análisis de errores</td></tr>
<tr><td>11</td><td>6–11/12</td><td>Prototipo, asistente por Telegram y borrador del informe</td></tr>
<tr><td>12</td><td>12–16/12</td><td>Informe final y preparación de la defensa</td></tr>
</tbody>
</table>

Si falta tiempo, lo primero que se deja afuera es el reentrenamiento anual y la alternativa con *transformers*.

<div class="salto"></div>

## 12. Tutor

Reynier Leyva La O, docente de la Diplomatura de Posgrado en Inteligencia Artificial (Facultad de Ingeniería, UNCuyo).

## Referencias

- Fernández Gazzaniga, A. (2026). *Predicción de productividad inicial en pozos de shale gas de Vaca Muerta mediante machine learning*. Tesis de maestría, Universidad Torcuato Di Tella. https://repositorio.utdt.edu/handle/20.500.13098/14415
- Gilardone, C., Canel, C., Albuquerque, L., Ruiz Benitez, M. I. y Cabello, A. (2021). Vaca Muerta’s productivity and economic performance: 7 years in review. *SPE Annual Technical Conference and Exhibition*. https://doi.org/10.2118/206344-MS
- Ochoa, J., Gardland, L. E., Hollund, K. U., Salazar, J. J., Pyrcz, M. y Zhang, H. (2022). Data analytics and machine learning workflows for optimization of unconventional assets. Case study: Neuquén Basin, Vaca Muerta Play. En *11º CONEXPLO, Simposio de Desarrollo de Vaca Muerta* (pp. 301–325). IAPG.
- Secretaría de Energía de la Nación. «Producción de pozos de gas y petróleo no convencional» y «Datos de fractura de pozos (Adjunto IV)». `datos.energia.gob.ar`. Licencia CC BY 4.0.

<div class="salto"></div>

## Anexo A. Correspondencia con los criterios de evaluación

| Criterio | Cómo se aborda |
|---|---|
| Definición del problema | Estimar Q12 antes de que el pozo produzca, con destinatarios identificados y la curva tipo como práctica actual (secciones 2 a 4) |
| Objetivos | Seis objetivos específicos, cada uno con su forma de verificación (sección 6) |
| Fundamentación | Antecedente directo y trabajos sobre Vaca Muerta y validación temporal (sección 4) |
| Aplicación de IA | Regresión supervisada y un asistente con modelo de lenguaje (secciones 7 y 8) |
| Datos | Fuente oficial abierta, auditoría con reglas previas y partición temporal (sección 9) |
| Desarrollo | *Pipelines* reproducibles, prototipo y asistente por Telegram |
| Evaluación | MAE en m³, sesgo por año, referencia explícita, regla de selección previa y prueba única; preguntas de prueba para el asistente |
| Resultados | Interpretación por año, operadora y longitud de rama |
| Ética y seguridad | Anexo B |
| Innovación y aporte | Petróleo con evaluación temporal, análisis de extrapolación y acceso conversacional a los resultados |
| Conclusiones | Solo sobre lo medido, sin afirmaciones sobre optimización de diseños |
| Documentación | Bitácora, diseño congelado y auditoría como anexos del informe |
| Defensa oral | Capacidad de comunicación y fundamentación de decisiones, que se demostrará en la exposición final |

**Modalidad:** análisis y explotación de datos para predicción (§3.3), con un prototipo (§3.1) y un componente de IA generativa (§3.4).

**Integración con los módulos de la Diplomatura.**

| Módulo | Uso en el trabajo |
|---|---|
| M1. Introducción a la IA | IA estrecha que apoya el criterio de quien planifica, sin reemplazarlo |
| M2. Seguridad y ética | Sesgo por operadora, calidad de los datos, cambio de contexto entre años y supervisión humana |
| M3. Minería de datos | KDD y ETL: selección, limpieza, integración de producción y fractura, transformación |
| M4. Fundamentos de machine learning | Regresión supervisada, regularización, sesgo-varianza, árboles y *boosting*, validación y selección de modelos |
| M5. Deep learning | *Transformers* para datos tabulares, solo como plan alternativo si ningún modelo propuesto mejora a la referencia por área |
| M7. Chatbots y agentes de IA | Asistente por Telegram que usa el prototipo como herramienta |
| M8 y M9. IA generativa e ingeniería de prompts | Diseño de las instrucciones del asistente, control de alucinaciones y verificación de sus respuestas |

Algunas decisiones difieren de lo visto en clase y se justificarán en el informe: la partición es por año y no aleatoria, la métrica principal es MAE y no MSE, y LightGBM se presenta como una implementación de *boosting*.

## Anexo B. Riesgos éticos y limitaciones previstas

- **Sesgo por operadora.** YPF aporta la mayoría de los pozos, así que el modelo puede reflejar sobre todo sus prácticas. Se informará el error por operadora.
- **Uso en decisiones económicas.** Las estimaciones pueden alimentar decisiones de inversión o proyecciones de regalías. Hace falta supervisión humana y reportar la incertidumbre.
- **Ambiente.** La arena por pozo creció mucho en los últimos años. Este trabajo no optimiza diseños de fractura y no debe usarse para justificar tratamientos con más arena y agua.
- **Asistente conversacional.** Un modelo de lenguaje puede dar respuestas falsas con seguridad. El asistente va a responder solo con los datos, la documentación y el modelo; va a mostrar la estimación como una referencia, acompañada del error que se mida en la etapa de evaluación final, no como un valor cierto, y va a decir cuándo no sabe.
- **Calidad de los datos.** Son declarados por las operadoras y pueden tener errores o rectificaciones.
- **Limitaciones.** No hay variables geológicas, así que se asume que la ubicación las representa. La cohorte 2025 está incompleta. Los resultados pueden no transferirse a pozos de gas ni a otras formaciones.
