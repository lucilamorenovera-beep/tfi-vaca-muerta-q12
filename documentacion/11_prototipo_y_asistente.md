---
title: "Etapa 11 · Prototipo y asistente por Telegram"
subtitle: "TFI · Producción de petróleo del primer año (Q12) de pozos horizontales nuevos de Vaca Muerta"
---

**Universidad Nacional de Cuyo · Facultad de Ingeniería · Diplomatura de Posgrado en Inteligencia Artificial**

**Estudiante:** Lucila Moreno · **Tutor:** Reynier Leyva La O · **Fecha:** 26/11/2026 (actualizado el 28/11/2026: memoria en Postgres; el 02/12/2026: modelo de lenguaje, controles fijos y repetición de la prueba 22; y el 09/12/2026: respaldo con Groq en lugar de Mistral y aviso de error al usuario; modelos definitivos: Gemini 3.5 Flash Lite y Groq gpt-oss-20b)

> **Declaración de uso de IA generativa (consigna §8).** Este documento, el código del prototipo (`prototipo/modelo.py`, `app.py`, `preparar_datos.py`, `verificar_tabpfn.py` y archivos de Docker), el cuaderno `notebooks/11_prototipo_colab.ipynb`, el workflow de n8n con su código y las instrucciones del agente (`prototipo/n8n/`), el `README.md` del prototipo, el script `src/figuras_entregables/e11_prototipo.py`, los gráficos de `resultados/prototipo/` y la figura de defensa F18 fueron generados con IA generativa (Claude, Anthropic), que también armó el workflow en n8n y lo publicó con la aprobación de la estudiante. Lucila creó las cuentas y cargó todas las claves (Telegram, Groq, Gemini, Mistral, Google Cloud, Brevo y ngrok), corrió el cuaderno en Google Colab y probó el asistente en Telegram. Claude verificó cada cifra de las pruebas contra las ejecuciones de n8n y los mails recibidos. La estudiante es responsable de su pertinencia.

**Marcas:** [V] verificado con los datos o con las ejecuciones; [S] supuesto o interpretación; [D] decisión de la estudiante.

## 1. Objetivo y resultado en pocas líneas

El plan pide que otra persona pueda ejecutar el flujo: dar el diseño de un pozo nuevo y obtener el Q12 estimado del modelo final y el de la referencia por área. La propuesta para la diplomatura suma un objetivo: un **asistente por Telegram** que use el prototipo y se evalúe con preguntas de prueba preparadas antes de usarlo.

**Resultado**

1. **Prototipo ejecutable.** Un servicio en Python (`prototipo/app.py`) recibe el diseño de un pozo y devuelve las dos estimaciones con sus avisos y el error esperado. Corre en Google Colab con GPU, siguiendo el cuaderno `11_prototipo_colab.ipynb` y el `README.md` [V].
2. **El prototipo es el mismo modelo de la prueba.** Entrenado otra vez con 2016–2023, reproduce las predicciones oficiales de TabPFN (a) con una diferencia máxima de 0,20 % en GPU [V].
3. **Asistente por Telegram en n8n.** Pide usuario y clave, estima pozos, manda un gráfico de contexto con pozos reales parecidos, devuelve los datos de un pozo de la base por su número, envía las respuestas por mail y deja todo registrado [V].
4. **Ninguna cifra sale del modelo de lenguaje.** Las estimaciones y los datos vienen de herramientas y pasos fijos; el agente solo entiende la pregunta y redacta [V].
5. **Evaluación con 22 pruebas.** En el primer intento, 18 bien y 4 parciales, ninguna mal. Las 17 preparadas antes de usarlo terminaron todas bien después de una corrección; de las 5 funciones nuevas, 4 bien y 1 parcial (la 22), que el 02/12 quedó bien con un paso fijo (§7) [V].

## 2. Qué modelo usa el prototipo

| Modelo | Papel | Error esperado (MAE en la prueba 2024–2025) |
|---|---|---|
| Referencia por área (a): mediana de Q12 del área | **Elegido por la regla de selección** (etapa 8) | 13.087 m³ |
| TabPFN (a): *transformer* preentrenado para tablas, cinco semillas | **Secundario**, informado al lado | 10.488 m³ (pozos típicos: 8.815 m³; 57 % dentro de ±25 %) |

Decisiones de esta etapa:

- **Se muestran los dos modelos** [D]. La regla eligió la referencia (a) en 2023 y eso no cambia. Mostrar TabPFN (a) es una **decisión posterior a ver la prueba**: la prueba mostró que los modelos de aprendizaje le ganan a la referencia (etapa 9), y se declara en el informe. No cambia la elección ni ningún resultado.
- **Modelo final con todos los pozos 2016–2025** (decisión del 17/11). Mismo modelo, forma del objetivo y configuración de la etapa 8; solo se suman datos. La referencia usa los 1606 pozos y TabPFN 1594, porque excluye del ajuste los 12 con arranque irregular (adenda 01). Así la referencia queda recalculada con el último año, como sugirió la P3 (etapa 10, §11) [V].
- **Cinco semillas combinadas con la mediana** [D]. Se informa también el rango de las cinco, como medida simple de la variación del modelo.
- **El modelo final no tiene prueba propia.** Su error esperado es el que midió la prueba 2024–2025, y así lo dice cada respuesta.
- **Avisos.** Siguen los pendientes de la etapa 10:
  - rama mayor que 4477 m, la máxima de 2016–2023: ahí el error se duplicó en la prueba;
  - áreas con menos de 5 pozos: la referencia usa la mediana general y TabPFN las trata como «otras»;
  - operadoras distintas de YPF, donde el error fue mayor;
  - años posteriores a 2025;
  - datos fuera de los rangos de plausibilidad de la auditoría, que pasan a faltantes (espaciado entre etapas de 20 a 300 m, arena de 0,3 a 10 t/m, agua de 3 a 100 m³/m y presión de 5000 a 20.000 psi). Una rama menor que 500 m no se estima, porque no es un pozo horizontal de la base.

## 3. Cómo está armado el asistente

![Cómo está armado el asistente (figura de defensa F18)](../informe/figuras/F18_asistente_telegram.png)

**Lectura.** El usuario escribe en Telegram y **n8n** controla primero el acceso: usuario y clave contra una planilla de Google, sesión de 12 horas y bloqueo de 15 minutos después de 5 intentos fallidos. Con sesión, el mensaje pasa a un **agente de IA**. El modelo de lenguaje es Gemini 3.5 Flash Lite; si falla después de tres intentos, la consulta pasa a un agente de respaldo con `gpt-oss-20b` en Groq (dos intentos con 5 s de espera), con las mismas instrucciones, herramientas y memoria (hasta el 28/11 Groq era el principal; entre el 28/11 y el 09/12 el respaldo fue Mistral Small; ver §8). El agente recuerda los últimos 20 mensajes de cada chat, guardados en una base Postgres como en el workflow Team_2 (corrección del tutor, 28/11). El agente decide qué herramienta usar y les pasa los datos del pozo:

- `estimar_referencia` calcula la mediana por área dentro de n8n, así que funciona siempre;
- `estimar_tabpfn` llama al servicio de Colab por un túnel de ngrok con dirección fija;
- `consultar_pozo` busca un pozo por su número en la planilla de 1606 pozos;
- `enviar_por_mail` manda por mail lo que el usuario pide.

Después de responder vienen **pasos fijos, sin modelo de lenguaje**:

- un control de la respuesta: si dice que envió algo y no se usó `enviar_por_mail`, se reemplaza por un aviso (02/12);
- el registro de la consulta en una planilla;
- los 5 pozos reales de diseño más parecido;
- el gráfico de contexto;
- el mail, si el usuario lo activó.

Antes del agente, el control de acceso resuelve los comandos y, desde el 02/12, también los pedidos de historial en lenguaje natural («las últimas 10 consultas»), que se tratan como `/historial` sin pasar por el modelo de lenguaje.

En total el workflow tiene 34 nodos [V].

Por qué así: un modelo de lenguaje puede inventar o alterar cifras («alucinaciones», M8). Por eso las cifras salen de herramientas y de código, y el agente solo las comunica. Las instrucciones del agente le piden:

- copiar los números tal cual y redondear a la centena;
- no completar datos que el usuario no dio;
- no decir que TabPFN no está disponible sin haberlo llamado;
- negarse a optimizar diseños.

## 4. Cómo lo ejecuta otra persona

El `README.md` del prototipo explica la puesta en marcha desde cero:

- las tres planillas de Google y la cuenta de servicio que las lee;
- cómo importar el workflow en n8n y qué credenciales cargar;
- la cuenta gratuita de ngrok para la dirección fija;
- el uso diario: abrir el cuaderno en Colab con GPU T4 y *Ejecutar todo*.

El cuaderno verifica el modelo, abre el túnel y prueba un pozo de Loma Campana.

**Condición para avanzar.** El 26/11/2026 Lucila siguió esas instrucciones con el cuaderno nuevo [V]:

- la verificación dio `[OK]`;
- la celda del túnel mostró la dirección fija;
- la prueba respondió con el código 200;
- el bot de Telegram respondió con las dos estimaciones (ejecución 1804 de n8n).

La condición se dio por cumplida con esa ejecución [D].

**Sin Colab:** el mismo servicio corre en cualquier computadora con Python 3.13 o con Docker (§5 del README). En la computadora de Lucila, Windows bloqueó una vez una biblioteca de pandas; por eso Colab es el camino recomendado.

## 5. El TabPFN del prototipo es el de la prueba

`verificar_tabpfn.py` entrena el TabPFN (a) del prototipo con 2016–2023, como en la etapa 9. Después predice 20 pozos de prueba elegidos al azar con las cinco semillas y compara esas 100 predicciones con `resultados/prueba/predicciones.csv`. Es solo un control: no elige ni ajusta nada.

![Diferencia máxima entre el TabPFN del prototipo y el de la prueba](../resultados/prototipo/11_verificacion_tabpfn.png)

**Lectura.** Con la GPU T4 de Colab, la mayor diferencia entre las 100 predicciones fue de **0,20 %**: es el mismo modelo, con las mismas versiones (TabPFN 10.2.0) [V]. En CPU la diferencia llegó a **3,85 %**, por encima de la tolerancia del 2 %, porque TabPFN no da exactamente los mismos números en otro hardware [V]. En CPU el servicio funciona, pero las cifras oficiales son las de GPU. Por eso el cuaderno pide GPU T4.

## 6. Ejemplo de respuesta

Pregunta: «Loma Campana, rama 3000 m, 48 etapas, 9000 t de arena» (ejecución 1804, 26/11/2026). El bot respondió:

- **referencia por área:** 35.600 m³;
- **TabPFN (a):** 37.700 m³, con un rango de las cinco semillas de 37.600 a 38.600 m³;
- **avisos:** faltan la operadora, el agua, la presión y el tipo de terminación; no se dio la ubicación; y el año 2026 es posterior a los datos;
- **error esperado:** 13.087 y 10.488 m³ [V].

Además mandó el gráfico de contexto. Esta es una recreación con el mismo criterio, generada por `e11_prototipo.py`:

![Gráfico de contexto del ejemplo (recreación del gráfico que manda el bot)](../resultados/prototipo/11_ejemplo_grafico_contexto.png)

**Lectura.** Las barras muestran el Q12 observado de los 373 pozos de Loma Campana entre 2016 y 2025. La referencia es su mediana: 35.632,8 m³, que el bot redondea a 35.600 m³ [V]. TabPFN da 37.700 m³, y la zona sombreada marca ± 10.488 m³, el error medio de la prueba. Los **triángulos verdes** son los 5 pozos reales de diseño más parecido: rama, etapas por metro, arena y agua por metro y año, estandarizados. Produjeron entre 10.408 y 48.947 m³ [V].

El gráfico deja ver dos cosas que un solo número esconde:

- con un mismo diseño hubo pozos de 10 mil y de casi 50 mil m³;
- la estimación cae en el centro de lo que produjeron pozos parecidos [S].

Los pozos parecidos no son una predicción: sirven para comparar. Su lista corta va debajo del gráfico, y en el mail va una tabla con todos sus datos.

En la primera versión los pozos parecidos se apilaban como barras verdes y las dos estimaciones se dibujaban en el centro de su intervalo de 5000 m³. Con 35.600 y 37.700 m³, las dos líneas quedaban superpuestas. Lucila lo observó y se cambió por líneas en el valor exacto y triángulos.

## 7. Evaluación del asistente

Las preguntas de prueba están en la pestaña «Evaluación» de la planilla de registro. Cada una tiene el mensaje, el comportamiento esperado y el resultado de cada ronda. Cada cifra estimada se comparó con la salida de las herramientas en las ejecuciones de n8n.

![Resultado de las pruebas del asistente por ronda](../resultados/prototipo/11_evaluacion_asistente.png)

**Lectura.**

- **Ronda 1 (25/11).** Las 17 preguntas preparadas antes de usarlo, que cubren presentación, comandos, pozos completos e incompletos, áreas ambiguas o inexistentes, ramas extremas, datos fuera de rango, preguntas sobre el TFI, intentos de optimizar, temas ajenos y cierre de sesión. Resultado: **14 bien y 3 parcial**, ninguna mal [V]. Las parciales fueron tres:
  - el agente no le pasó la operadora a TabPFN;
  - en un área inexistente dijo que TabPFN no estaba disponible sin llamarlo;
  - ante «¿cuánta arena tengo que poner?» respondió «no lo sé» sin explicar por qué.
- **Ronda 2 (25/11).** Se corrigieron las instrucciones del agente y un error del paso de pozos parecidos, y se repitieron las tres: **17 de 17 bien** [V].
- **Ronda 3 (26/11).** Las 5 funciones agregadas ese día:
  - la consulta de un pozo devolvió los 8 datos idénticos a la planilla;
  - el mail con la última consulta llegó;
  - `/historial` sin mail pidió registrarlo;
  - `/historial` mandó las 10 últimas consultas.

  La parcial: pedir «las últimas 10 consultas» en lenguaje natural antes de publicar `/historial` hizo que el agente las reescribiera de memoria, con las cifras reformateadas. Se le indicó que recomiende `/historial` [V].
- **Repetición de la prueba 22 (02/12).** Con Gemini como modelo principal, la instrucción no alcanzó [V]:
  - ejecuciones 1840–1841: no recomendó `/historial`, pidió el correo y respondió que había enviado el historial sin llamar a ninguna herramienta; el mail no llegó (afirmó una acción que no hizo);
  - se agregó un control fijo en «Respuesta del agente» y una regla en las instrucciones («nunca digas que enviaste o hiciste algo si no llamaste a la herramienta»);
  - ejecución 1842: llamó a `enviar_por_mail`, pero mandó la conversación reescrita desde su memoria;
  - se agregó en «Control de acceso» un paso fijo que trata esos pedidos como `/historial`;
  - ejecución 1845: el mail llegó con 0 consultas, porque los títulos de la pestaña Registro se habían cambiado el 28/11 y el registro no funcionaba desde entonces; se restauraron;
  - ejecución 1846: respuesta inmediata y mail con las últimas 10 consultas copiadas del registro: **bien**.

Un detalle: en la ronda 2 el agente completó con 0 el agua y la presión que el usuario no había dado. Las reglas de plausibilidad los trataron como faltantes, así que no cambió la cifra, pero se corrigió para que no vuelva a pasar [V].

## 8. Problemas y decisiones técnicas

| Problema | Decisión |
|---|---|
| Hugging Face Spaces con Docker pasó a requerir un plan pago | TabPFN corre en Google Colab, gratis y con GPU, expuesto por un túnel |
| La API de Claude (Anthropic) requería cargar crédito | Modelo de lenguaje gratuito: primero Gemini; ante errores 503 por saturación, Groq como principal y Gemini de respaldo, con 3 reintentos [D]. Después del 28/11 quedó Gemini 3.1 Flash Lite como principal y un agente de respaldo con Mistral Small. El 09/12, Gemini devolvió 503 por saturación y Mistral rechazó la consulta por exigir suscripción (402): el respaldo pasó a Groq. Con `gpt-oss-120b` se superaba el límite gratuito de 8.000 tokens por minuto, y Gemini 2.5 Flash y Llama 4 Scout no estaban disponibles en las cuentas; quedaron **Gemini 3.5 Flash Lite** como principal y **Groq `gpt-oss-20b`** como respaldo (versión activa `f4f74c5d…`), y `estimar_referencia` acepta la entrada como texto u objeto [D]. Con esta configuración se repitieron las 22 pruebas: todas correctas (ronda 4) |
| El túnel de Cloudflare cambia de dirección en cada sesión | Túnel de ngrok con dominio fijo gratuito; Cloudflare queda de respaldo en el cuaderno [D] |
| Telegram rechazaba mensajes con asteriscos (Markdown) | Envío en HTML con los caracteres especiales protegidos |
| La planilla de pozos, en configuración regional española, leía mal los decimales | Se subió una versión con números enteros |
| La lista de pozos parecidos era un mensaje aparte y repetía el gráfico | Gráfico único con los pozos en verde y una lista corta debajo; el detalle va por mail [D] |
| Al activar el mail después de consultar, la consulta anterior no llegaba | El bot guarda la última consulta y la envía al activar `/mail` [D] |
| La memoria del agente no sirve como historial (el modelo reescribe cifras) | `/historial` lee la planilla de registro y manda las consultas tal cual [D] |
| El agente afirmó haber enviado un mail sin llamar a la herramienta (02/12) | Control fijo en «Respuesta del agente» y regla en las instrucciones [D] |
| Si fallaban los dos modelos de lenguaje, el bot no respondía y el usuario no se enteraba (09/12) | Salida de error en «Asistente TFI (respaldo)» y en «Responder en Telegram»: aviso al usuario en Telegram y registro del evento `error` en la pestaña Registro (nodos «Avisar error en Telegram» y «Registrar error»; 36 nodos) [D] |
| El agente no seguía la instrucción de recomendar `/historial` | Los pedidos de historial en lenguaje natural se resuelven en «Control de acceso», sin modelo de lenguaje [D] |
| Los títulos de la pestaña Registro se cambiaron el 28/11 y el registro dejó de funcionar sin aviso | Se restauraron el 02/12; las consultas de esos días no quedaron registradas. El README advierte que no se cambien |
| La memoria simple de n8n se borraba si el servidor se reiniciaba | Memoria en Postgres con la credencial del proyecto, igual que el workflow Team_2 (sesión `tfi_` + número de chat, 20 mensajes); `/salir` borra la memoria de ese chat (corrección del tutor, 28/11) |

## 9. Limitaciones, riesgos y uso responsable

**Del modelo** (vienen de las etapas 9 y 10):

- error medio de unos 10 a 13 mil m³ por pozo;
- compresión hacia el medio: subestima los pozos muy productivos y sobrestima los flojos;
- no sirve para ramas más largas que las conocidas, áreas sin historia, pozos que paran ni pozos excepcionales;
- mejor desempeño en YPF, la operadora dominante;
- datos declarados por las operadoras y rectificables;
- sin variables geológicas.

**Del asistente:**

- **No optimiza diseños.** El modelo aprende asociaciones, no efectos causales: no sirve para justificar más arena o agua. El bot lo explica si se lo piden.
- **Supervisión humana.** Es una estimación para planificación. No debe usarse sola en decisiones de inversión ni en proyecciones de regalías.
- **Acceso y datos.** Las claves de los usuarios están en texto plano en una planilla: alcanza para un prototipo, no es un sistema seguro. El workflow está en el proyecto de n8n del tutor, que puede ver el workflow, las ejecuciones y los correos guardados en los datos del workflow. El registro guarda preguntas y respuestas con el identificador de chat.
- **Servicios externos gratuitos.** Gemini, Groq, QuickChart, Brevo y ngrok reciben las preguntas o los datos públicos de los pozos; Google puede usar lo enviado a Gemini gratuito. Los mails salen con el remitente de Gmail de la autora y pueden caer en Spam o en Notificaciones.
- **Disponibilidad.** TabPFN funciona solo mientras la pestaña de Colab está abierta, y Colab corta las sesiones largas o inactivas. Sin TabPFN, el bot responde con la referencia.
- **Memoria y textos del modelo de lenguaje.** Las conversaciones (los últimos 20 mensajes de cada chat) quedan guardadas en la base Postgres del proyecto del tutor hasta que el usuario escribe `/salir`. El mail a pedido lleva el texto que copia el agente y puede tener errores de copia; el mail automático, la tabla de pozos y `/historial` no pasan por el modelo.

## 10. Relación con la Diplomatura

| Concepto | Dónde aparece |
|---|---|
| Agentes con herramientas y chatbots (M7) | §3: el agente decide qué herramienta llamar; n8n orquesta el flujo |
| Alucinaciones y verificación; *human in the loop* (M8, M9) | §3 y §7: ninguna cifra sale del modelo de lenguaje; cada cifra de las pruebas se comparó con las herramientas |
| Ingeniería de *prompts* (M9) | §3 y §7: las instrucciones del agente se corrigieron con lo que mostraron las pruebas |
| Supervisión humana, transparencia y sesgos (M2) | §2 y §9: avisos en cada respuesta, error esperado, operadora dominante, no optimiza |
| *Distributional shift* (M2) | §2: avisos para ramas más largas que las conocidas y años posteriores a 2025 |
| Reglas de oro: no trabajar sobre los originales, verificar los resultados (M7) | §5: el prototipo se verificó contra las predicciones oficiales; los datos llevan su huella SHA-256 |
| Error de prueba como estimación del error futuro (M4, Parte 3) | §2: el modelo final no tiene prueba propia; su error esperado es el de 2024–2025 |

## 11. Pendientes

**Cierre de esta etapa:** condición para avanzar comprobada con la ejecución de Lucila del 26/11/2026; etapa terminada el 26/11/2026 [D].

**Para la etapa 12:**

- **Borrador del informe.** Lo redacta Lucila (decisión de autoría del 09/11) y pasa a la etapa 12. Para la metodología quedan:
  - las declaraciones anotadas en `ESTADO_ETAPAS.md`;
  - que mostrar TabPFN, la mediana de las cinco semillas y los pozos parecidos son decisiones posteriores a la prueba.
- ~~Repetir la prueba 22 (historial en lenguaje natural) con la instrucción nueva y anotarla en la planilla.~~ Hecho el 02/12 (§7).
- Para la defensa: mostrar el bot en vivo requiere abrir Colab con GPU antes. Si no hay GPU, la referencia sigue funcionando y la verificación del paso 3 no da `[OK]`.
- Decidir si se borra la tabla vieja de n8n «tfi_registro_bot», que no se usa.

## 12. Archivos de la etapa

- **Prototipo** (`prototipo/`):
  - `modelo.py`, `app.py`, `preparar_datos.py`, `verificar_tabpfn.py`, `descargar_pesos.py`, `Dockerfile` y `requirements.txt`;
  - `datos/pozos_2016_2025.csv` (huella `336e811a…` en `.sha256`) y `datos/pozos_planilla_google.csv`;
  - `README.md`.
- **Asistente** (`prototipo/n8n/`):
  - `workflow_telegram.json` (sin credenciales);
  - `prompt_sistema.md`;
  - código de los nodos: `control_acceso.js`, `respuesta_del_agente.js`, `referencia_n8n.js`, `pozos_parecidos_paso.js`, `grafico_contexto.js`, `preparar_mail.js`, `enviar_ultima.js` y `preparar_historial.js`.
- **Colab:** `notebooks/11_prototipo_colab.ipynb` (con ngrok y Cloudflare de respaldo) y zip de entrada `colab/etapa11_prototipo_colab.zip`.
- **Planillas de Google** (carpeta de Drive «TFI Vaca Muerta - Chatbot - DIA»): «Usuarios del bot», «Registro del bot» (pestañas Registro y Evaluación) y «Pozos 2016-2025».
- **Figuras:** `src/figuras_entregables/e11_prototipo.py`; `resultados/prototipo/11_ejemplo_grafico_contexto.png`, `11_evaluacion_asistente.png` y `11_verificacion_tabpfn.png`; figura de defensa `informe/figuras/F18_asistente_telegram.png` / `.svg`.
