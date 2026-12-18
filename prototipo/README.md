# Prototipo y asistente por Telegram: estimación de Q12 para pozos nuevos de Vaca Muerta

Trabajo Final Integrador de la Diplomatura de Posgrado en IA (FI–UNCuyo). Autora: Lucila Moreno.
Etapa 11 del plan de trabajo. Última actualización: 25/11/2026.

Este documento explica qué hace el prototipo, de qué partes está hecho y cómo ponerlo a
funcionar desde cero. Está pensado para que otra persona (el tutor, el jurado) pueda
reproducirlo sin ayuda.

## 1. Qué hace

Recibe el diseño de un pozo horizontal nuevo de petróleo de Vaca Muerta y devuelve **Q12**, el
petróleo producido en sus primeros 12 meses (m³), con dos modelos:

| Modelo | Papel | Error en la prueba 2024–2025 (MAE) |
|---|---|---|
| Referencia por área (a): mediana de Q12 del área | **Elegido por la regla de selección** (etapa 8) | 13.087 m³ |
| TabPFN (a): transformer preentrenado para tablas, cinco semillas | Secundario; mostrarlo es una decisión posterior a ver la prueba (se declara) | 10.488 m³ |

Los dos usan **todos los pozos 2016–2025** (1606; TabPFN sin los 12 con arranque irregular,
adenda 01) con la configuración de la etapa 8. No se eligió nada nuevo y el modelo final no tiene
prueba propia: su error esperado es el de la prueba 2024–2025. Las cinco semillas de TabPFN se
combinan con la **mediana** y se informa el rango.

Se usa desde un **bot de Telegram** con usuario y clave. Para cada estimación el bot manda la
respuesta con los dos modelos, avisos y error esperado, y un **gráfico** con la distribución del
Q12 observado del área, las dos estimaciones y los **5 pozos reales de diseño más parecido**
(triángulos verdes, con una lista corta debajo). También devuelve los datos reales de un pozo de
la base a partir de su número. Con `/mail correo` cada respuesta llega además por mail, con una
tabla completa de los pozos parecidos; al activarlo se envía la última consulta. `/historial`
manda por mail las últimas consultas del registro. Todas las consultas quedan en una planilla.

**Uso responsable.** Es una estimación para planificación y requiere supervisión humana. No sirve
para optimizar el diseño de fractura ni para justificar más arena o agua: el modelo aprende
asociaciones, no efectos causales. Los datos son declarados por las operadoras y pueden
rectificarse.

## 2. Cómo está armado

```
Telegram ──► n8n (servidor de la FI-UNCuyo)
               ├─ Leer usuarios ──► Control de acceso (usuario y clave, comandos /ayuda /ejemplo /areas;
               │                    un pedido de historial en lenguaje natural se trata como /historial)
               ├─ Agente (Gemini 3.5 Flash Lite; si falla 3 veces, agente de respaldo con Groq gpt-oss-20b,
               │          mismas instrucciones, herramientas y memoria)
               │    ├─ estimar_referencia  → código dentro de n8n (funciona siempre)
               │    ├─ estimar_tabpfn      → servicio Python en Google Colab, por un túnel de ngrok
               │    │                         con dirección fija (Cloudflare como respaldo)
               │    ├─ consultar_pozo      → planilla de pozos (datos reales de un pozo por su número)
               │    └─ enviar_por_mail     → Brevo, a pedido
               ├─ Respuesta (control: si dice que envió algo sin usar enviar_por_mail, se reemplaza
               │             por un aviso) ──► Registro (Google Sheets)
               ├─ ¿Hubo estimación? ──► Leer pozos ──► Pozos parecidos ──► Gráfico (QuickChart)
               ├─ Mail con gráfico y tabla de pozos, si el usuario activó /mail (Brevo)
               ├─ Memoria del agente en Postgres (credencial «RAG Agent», sesión tfi_<chat>, 20 mensajes)
               └─ Comandos: /mail (manda la última consulta) y /historial (lee el Registro)
```

Reglas de diseño: **ningún número sale del modelo de lenguaje**. Las estimaciones y los datos de
pozos vienen de las herramientas; el gráfico, los pozos parecidos, la tabla del mail y el historial
se arman con código a partir de las salidas de esas herramientas o de las planillas. El agente
entiende la pregunta y redacta. Diagrama: `vm/informe/figuras/F18_asistente_telegram.png`.

## 3. Archivos

| Archivo | Qué es |
|---|---|
| `modelo.py` | Lógica del prototipo: referencia, TabPFN (copia del código de las etapas 7 y 8), reglas de plausibilidad de la auditoría y avisos de la etapa 10 |
| `app.py` | Servicio web (FastAPI): `/salud`, `/opciones`, `/estimar`, `/docs` |
| `datos/pozos_2016_2025.csv` (+ `.sha256`) | 1606 pozos con las 14 entradas, Q12 y la bandera de arranque irregular |
| `datos/pozos_planilla_google.csv` | Versión simplificada (enteros) que se subió a la planilla de pozos |
| `preparar_datos.py` | Genera `pozos_2016_2025.csv` desde `vm/datos/procesados/tabla_pozos.csv` (verifica su huella) |
| `verificar_tabpfn.py` | Control: ajusta con 2016–2023 y compara 20 pozos con las predicciones oficiales de la etapa 9 |
| `descargar_pesos.py`, `Dockerfile`, `requirements.txt` | Para correr el servicio en un servidor con Docker (mismas versiones que la etapa 9) |
| `n8n/workflow_telegram.json` | El workflow completo de n8n, sin credenciales |
| `n8n/prompt_sistema.md` | Instrucciones del agente |
| `n8n/referencia_n8n.js`, `control_acceso.js`, `grafico_contexto.js`, `pozos_parecidos_paso.js`, `preparar_mail.js`, `enviar_ultima.js`, `preparar_historial.js` | El código de los nodos de n8n, por separado para poder leerlo |
| `vm/notebooks/11_prototipo_colab.ipynb` y `colab/etapa11_prototipo_colab.zip` | Cuaderno y archivos para levantar TabPFN en Colab |

## 4. Puesta en marcha desde cero

### 4.1 Planillas de Google (una sola vez)

En la carpeta de Drive «TFI Vaca Muerta - Chatbot - DIA»:

| Planilla | Hoja y columnas | Permiso de la cuenta de servicio |
|---|---|---|
| TFI Vaca Muerta - Usuarios del bot | `Usuarios`: usuario, clave, nombre, activo (si/no) | Lector |
| TFI Vaca Muerta - Registro del bot | `Registro`: fecha, usuario, chat_id, evento, pregunta, respuesta; `Evaluación`: preguntas de prueba | Editor |
| TFI Vaca Muerta - Pozos 2016-2025 | `Pozos`: idpozo, anio, area, operadora, rama_m, etapas, arena_t, agua_m3, q12_m3 | Lector |

Para recrear la de pozos, importar `datos/pozos_planilla_google.csv` (tiene solo enteros: con
configuración regional en español, Google interpreta mal los números con muchos decimales).

### 4.2 Cuenta de servicio de Google (una sola vez)

1. En Google Cloud, en un proyecto propio (el TFI usa «TFI - N8»), habilitar la **API de Google Sheets**.
2. Crear una **cuenta de servicio** (la del TFI es `CUENTA_DE_SERVICIO@PROYECTO.iam.gserviceaccount.com`) y una **clave JSON**.
3. Compartir las tres planillas con el correo de la cuenta de servicio, con los permisos de la tabla anterior.
4. Guardar el archivo JSON fuera de carpetas compartidas: es una clave privada.

### 4.3 n8n (una sola vez)

1. Importar `n8n/workflow_telegram.json` (menú del workflow → *Import from file*).
2. Crear y asignar las credenciales:

| Credencial | Dónde se consigue | Nodos |
|---|---|---|
| Telegram API | Token del bot (@BotFather) | Telegram Trigger, Responder en Telegram, Responder acceso, Borrar mensaje con clave, Enviar gráfico |
| Google Gemini (PaLM) API | aistudio.google.com → Get API key (gratis) | Gemini |
| Groq | console.groq.com → API Keys | Groq (respaldo) |
| Google Service Account | Correo y `private_key` del JSON de 4.2 | Leer usuarios, Leer pozos, Leer registro, consultar_pozo, Registrar consulta, Registrar acceso |
| Header Auth | Name `X-API-Key`, Value: una clave inventada (la misma que se usa en Colab) | estimar_tabpfn |
| Postgres | La base de datos con la tabla `n8n_chat_histories` (en el TFI, la credencial «RAG Agent» del proyecto del tutor, la misma que usa el workflow Team_2) | Memoria por chat, Borrar memoria del chat |
| Header Auth (otra) | Name `api-key`, Value: clave de la API de Brevo (brevo.com, plan gratuito; remitente verificado) | Enviar mail, enviar_por_mail |

3. Si las planillas son nuevas, reemplazar sus identificadores en los nodos de Google Sheets.
4. **Publish**.
5. Opcional: en @BotFather, `/setcommands` con `ayuda`, `ejemplo`, `areas`, `mail`, `historial`, `ingresar`, `salir`.

### 4.4 TabPFN en Colab (cada vez que se use)

**Una sola vez (dirección fija):** crear una cuenta gratuita en ngrok.com, copiar el *Authtoken* y el
dominio fijo gratuito (menú *Domains*, por ejemplo `algo.ngrok-free.dev`), y guardarlos en Colab →
ícono de la llave (*Secretos*) como `NGROK_AUTHTOKEN` y `NGROK_DOMAIN`, con acceso habilitado para el
cuaderno. Opcional: `API_TOKEN` con la clave `X-API-Key`. En n8n, el nodo **estimar_tabpfn** apunta a
`https://<dominio>/estimar` con el encabezado `ngrok-skip-browser-warning` (el del TFI:
`TU_DOMINIO.ngrok-free.dev`). El token de ngrok es secreto; el dominio no.

**Cada vez que se use:**

1. Abrir `11_prototipo_colab.ipynb` en Colab. *Entorno de ejecución → Cambiar tipo → GPU T4* (en CPU funciona, pero la verificación no da `[OK]`, ver §6).
2. *Ejecutar todo*. Subir `etapa11_prototipo_colab.zip` cuando lo pida (y la clave `X-API-Key`, si no está en Secretos).
3. La celda 3 tiene que terminar en `[OK]`: el prototipo reproduce TabPFN (a) de la prueba (con GPU, diferencia máxima 0,20 %).
4. La celda 6 tiene que mostrar «DIRECCIÓN FIJA DEL SERVICIO» y la 7, el código 200. No hay que tocar n8n. (Sin los secretos de ngrok usa Cloudflare: copiar la dirección temporal en **estimar_tabpfn** y **Publish**.)
5. Dejar la pestaña de Colab abierta. Si se cierra, el bot sigue respondiendo con la referencia y avisa que TabPFN no está disponible.

### 4.5 Usar el bot

El bot se llama **@Q12_VACAMUERTA_CHATBOT** (en Telegram, el nombre de usuario no distingue mayúsculas): se busca por ese nombre o con el código QR de `vm/informe/figuras_informe/qr_bot_telegram.png`. Solo responden las consultas de usuarios registrados en la planilla de usuarios.

En Telegram: `/ingresar usuario clave` (el bot borra ese mensaje), y después la consulta en
lenguaje natural, por ejemplo «¿Cuánto produciría un pozo de YPF en Loma Campana con 3000 m de
rama, 48 etapas y 9000 t de arena?» o «dame la información del pozo 165360». La sesión dura 12
horas; `/salir` la cierra. `/mail tu@correo.com` activa el envío por mail (y manda la última
consulta); `/mail no` lo desactiva. `/historial`, `/historial 20` o `/historial hoy` mandan por mail
las consultas guardadas en el registro. Los mails pueden llegar a la pestaña Notificaciones o a Spam.

**Dar o quitar acceso:** agregar una fila en la planilla de usuarios con `activo` = si; para
quitarlo, poner `activo` = no o borrar la fila (corta también la sesión abierta). Tras 5 intentos
fallidos el chat queda bloqueado 15 minutos.

## 5. Ejecutar el servicio sin Colab

Con Python 3.13, desde esta carpeta:

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/Mac: source .venv/bin/activate)
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
set TABPFN_ALLOW_CPU_LARGE_DATASET=1     # Linux/Mac: export TABPFN_ALLOW_CPU_LARGE_DATASET=1
uvicorn app:app --port 7860
```

y abrir `http://localhost:7860/docs`. Con Docker: `docker build -t vm-q12 .` y
`docker run -p 7860:7860 vm-q12`. Si Windows bloquea una DLL de pandas (pasó una vez en la
computadora de trabajo, probablemente por Smart App Control), usar Colab o Docker.

## 6. Problemas conocidos

- **Colab corta las sesiones** inactivas (alrededor de una hora y media) o largas (unas 12 horas): hay que volver a *Ejecutar todo*. Con ngrok la dirección no cambia; el plan gratuito admite un solo túnel a la vez (el cuaderno abierto en dos pestañas hace fallar la celda 6).
- **pyngrok cambió la forma de pedir el dominio fijo** (`url`, `domain` o `hostname` según la versión): el cuaderno prueba las tres.
- **CPU frente a GPU:** en CPU las predicciones de TabPFN difieren hasta un 3,9 % de las de la prueba (GPU); con GPU, 0,20 %.
- **Gemini gratuito puede saturarse** (error 503): el agente reintenta hasta 3 veces y, si sigue fallando, la consulta pasa al agente de respaldo con Groq (gpt-oss-20b; 2 intentos con 5 s de espera, para no superar el límite gratuito de tokens por minuto). Hasta el 09/12/2026 el principal era Gemini 3.1 Flash Lite, que se saturaba con frecuencia, y el respaldo, Mistral Small, que pasó a exigir una suscripción paga (error 402); gpt-oss-120b superaba el límite de 8.000 tokens por minuto de Groq gratuito. Si el respaldo también falla, o falla el envío de la respuesta, el bot avisa al usuario en Telegram que no pudo responder y registra el evento `error` en la pestaña Registro (nodos «Avisar error en Telegram» y «Registrar error», agregados el 09/12/2026).
- **No cambiar los títulos de la pestaña «Registro»** (`fecha, usuario, chat_id, evento, pregunta, respuesta, modelo, duracion_s`): los nodos que registran y `/historial` los usan como nombres de columna. El 28/11 se cambiaron y el registro dejó de funcionar sin aviso hasta el 02/12; las consultas de esos días no quedaron registradas.
- **Gemini no siempre sigue las instrucciones de las herramientas:** el 02/12 afirmó haber enviado un mail sin llamar a `enviar_por_mail`. Por eso el nodo «Respuesta del agente» controla esa afirmación y los pedidos de historial se resuelven sin el modelo de lenguaje.
- **Formato de Telegram:** los mensajes se envían en HTML con los caracteres especiales protegidos; en Markdown, un asterisco suelto hacía fallar el envío.
- **Hugging Face Spaces** dejó de ofrecer servicios gratuitos con Docker: por eso TabPFN corre en Colab.

## 7. Evaluación del asistente

Pestaña «Evaluación» de la planilla de registro. 17 preguntas preparadas antes de usarlo. Ronda 1
(25/11): 14 bien, 3 parcial. Después de corregir las instrucciones del agente y un error del paso
de pozos parecidos, ronda 2 de las tres parciales: 17 de 17 bien. Ronda 3 (26/11), funciones nuevas
(pruebas 18 a 22: consulta de un pozo, mail después de una consulta, /historial con y sin mail, y
pedido de historial en lenguaje natural): 4 bien y 1 parcial (la 22). La 22 se repitió el 02/12: el
agente no siguió la instrucción y llegó a afirmar un envío que no hizo; se resolvió con un paso fijo
en «Control de acceso» y, al repetirse, dio bien (ejecución 1846). Cada cifra se comparó con las salidas de las herramientas en las ejecuciones de n8n.

## 8. Limitaciones para declarar

- Las claves de los usuarios están en texto plano en una planilla de Google: alcanza para un prototipo, no es un sistema de acceso seguro.
- El workflow está en el proyecto de n8n del tutor: él puede verlo, incluido el registro de ejecuciones.
- El registro guarda las preguntas y respuestas con el identificador de chat de Telegram.
- Gemini y Groq (planes gratuitos) y QuickChart son servicios externos: reciben las preguntas o los datos del gráfico (todos públicos). Google puede usar lo enviado a Gemini gratuito para mejorar sus modelos.
- Mostrar TabPFN, la mediana de cinco semillas y los pozos parecidos son decisiones posteriores a la prueba 2024–2025; no cambian la elección del modelo ni ningún resultado.
- Los correos registrados con `/mail` y la última consulta de cada usuario (con su respuesta) se guardan en los datos estáticos del workflow de n8n, no en una planilla; también los ve quien tenga acceso al workflow.
- El registro anota los eventos de mail (alta, baja, historial) con el usuario, pero no el contenido de los mails.
- El mail a pedido (`enviar_por_mail`) lleva el texto que copia el agente: pasa por el modelo de lenguaje y puede tener errores de copia. El mail automático, la tabla de pozos y `/historial` no pasan por el modelo.
- La memoria del agente guarda los últimos 20 mensajes de cada chat en una base Postgres (tabla `n8n_chat_histories`, sesión `tfi_` + número de chat), como el workflow Team_2: ya no se pierde si n8n se reinicia, pero las conversaciones quedan guardadas en una base de datos que administra el tutor. `/salir` borra la memoria de ese chat. El historial confiable de consultas sigue siendo el de la planilla.
- Los mails salen por Brevo con el remitente de Gmail de la autora: pueden caer en Spam o en Notificaciones.
- Las imágenes del gráfico quedan alojadas en QuickChart (servicio externo gratuito) y el mail solo las enlaza: si el servicio las borra, en mails viejos la imagen deja de verse.

## 9. Datos, licencias y atribución

- Datos: Secretaría de Energía de la Nación, «Producción de petróleo y gas por pozo» y «Datos de fractura de pozos (Adjunto IV)», `datos.energia.gob.ar`, licencia CC BY 4.0. Descargados el 05/11/2026 y procesados con las reglas de la auditoría del TFI.
- Built with PriorLabs-TabPFN. TabPFN v2: Hollmann et al. (2025), *Nature*. Pesos v2 bajo la licencia de Prior Labs (Apache 2.0 con requisito de atribución).

## 10. Declaración de uso de IA

El código del prototipo, el workflow de n8n, las instrucciones del agente y este documento fueron
generados con IA (Claude, Anthropic) a pedido de la autora. La autora probó el asistente con las
preguntas de prueba y revisó los resultados; la verificación de las cifras contra las ejecuciones
de n8n también la hizo Claude. Ver la bitácora de uso de IA del TFI.
