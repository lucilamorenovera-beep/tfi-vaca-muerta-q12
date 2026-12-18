# Estimación del Q12 de pozos nuevos de Vaca Muerta con aprendizaje automático

Trabajo Final Integrador de la Diplomatura de Posgrado en Inteligencia Artificial (Facultad de Ingeniería, UNCuyo).
Autora: Lucila Moreno. Tutor: Ing. Reynier Leyva La O.

El trabajo estima la producción acumulada de petróleo de los primeros doce meses (Q12, en m³) de pozos horizontales nuevos de Vaca Muerta. La estimación usa la ubicación y el diseño de fractura de cada pozo. Se compararon cinco modelos con una referencia por área, con una partición temporal: entrenamiento 2016–2022, validación 2023 y prueba 2024–2025. El repositorio contiene el código, los cuadernos, los resultados, el prototipo del servicio de estimación y el flujo del asistente de Telegram.

## Datos

Los datos son públicos y provienen de la Secretaría de Energía de la Nación, con licencia CC BY 4.0:

- Producción de petróleo y gas por pozo (Capítulo IV): https://datos.gob.ar/dataset/energia-produccion-petroleo-gas-por-pozo-capitulo-iv (archivo `noconv.csv`, no incluido por su tamaño).
- Datos de fractura de pozos de hidrocarburos (Adjunto IV): http://datos.energia.gob.ar/dataset/71fa2e84-0316-4a1b-af68-7f35e41f58d7 (archivo `fractura.csv`).

Se usó la versión descargada el 05/11/2026. Para reproducir el trabajo, descargá `noconv.csv`, guardalo en `datos/originales/` y verificá las huellas con `sha256sum -c SHA256SUMS.txt`. Una versión más nueva del portal da otras huellas y puede cambiar los conteos.

La tabla de pozos auditada, lista para modelar, está en `datos/procesados/tabla_pozos.csv` (1.606 pozos, con su huella SHA-256).

## Estructura

| Carpeta | Contenido |
|---|---|
| `datos/` | Originales (con sus huellas) y tabla de pozos procesada |
| `documentacion/` | Documento de cada etapa, diseño experimental congelado y sus adendas con huellas SHA-256, diccionario de datos y procedencia (`fuente.json`) |
| `src/` | Programas de cada etapa, numerados según el orden de ejecución |
| `notebooks/` | Cuadernos de Google Colab que corren los programas que necesitan GPU o más memoria |
| `config/` | Configuración del modelo final fijada en la etapa 8, con su huella |
| `resultados/` | Salidas de cada etapa: auditoría, validación, prueba, análisis de errores y figuras |
| `prototipo/` | Servicio de estimación (FastAPI), cuaderno para correrlo en Colab y flujo de n8n del asistente de Telegram |
| `evaluacion_asistente/` | Preguntas de evaluación del asistente con sus respuestas y resultados |

## Orden de ejecución

Los programas se corren desde la raíz del repositorio. Los que figuran con cuaderno se corrieron en Colab.

| Etapa | Programa | Cuaderno |
|---|---|---|
| 1. Fuentes | `src/01_inspeccion_fuentes.py` | — |
| 2. Auditoría | `src/02_auditoria.py` | `notebooks/02_auditoria.ipynb` |
| 4. Tabla de pozos | `src/04_tabla_pozos.py` | `notebooks/04_exploracion.ipynb` |
| 5. Referencia por área | `src/05_referencia.py` | `notebooks/05_referencia_colab.ipynb` |
| 6. Ridge | `src/06_ridge.py` | `notebooks/06_ridge_colab.ipynb` |
| 7. Random Forest y LightGBM | `src/07_random_forest.py`, `src/07_lightgbm.py`, `src/07_comparacion.py` | `notebooks/07_*_colab.ipynb` |
| 8. Forma por metro, modelos fundacionales y selección | `src/08_*.py`, `src/router_*.py` | `notebooks/08*_colab.ipynb`, `notebooks/router_02_pliegues_colab.ipynb` |
| 9. Prueba 2024–2025 (una sola vez) | `src/09_prueba.py` | `notebooks/09_prueba_colab.ipynb` |
| 10. Análisis de errores | `src/10_*.py` | `notebooks/10_analisis_colab.ipynb` |
| 11. Prototipo y asistente | `prototipo/` | `notebooks/11_prototipo_colab.ipynb` |

La etapa 3 (diseño congelado) no tiene código: es el documento `documentacion/03_diseno_congelado.md` con sus adendas.

Los modelos no se guardan entrenados. Cada cuaderno los entrena con semillas fijas y el prototipo entrena el modelo final al iniciar. Las instrucciones están en `prototipo/README.md`.

## Claves y datos personales

El repositorio no contiene claves. Las credenciales del bot de Telegram, de los modelos de lenguaje, del servicio de correo, de Google y de ngrok se cargan en n8n o en los Secretos de Colab. En el flujo exportado, los identificadores de las planillas, el correo remitente y el dominio de ngrok están reemplazados por marcadores (`ID_PLANILLA_USUARIOS`, `TU_CORREO@ejemplo.com`, `TU_DOMINIO.ngrok-free.dev`).

## Uso de inteligencia artificial generativa

El código, las tablas, las figuras y los documentos de cada etapa se generaron con Claude (Anthropic) a partir de indicaciones de la autora, que los verificó. El detalle está en el Anexo C del informe.
