# Revisión cruzada de la etapa 10: OpenCode (Hy4, Tencent)

**Fecha:** 20/11/2026 · **Pedido:** Lucila ("ya está la etapa 10, revisá junto con Claude"). Autor de los entregables: Claude (Anthropic). Revisión independiente: OpenCode/Hy4, con código propio (numpy 2.5.4, pandas 3.1.1, Python 3.14.7), sin importar los scripts del proyecto.

## 1. Qué se verificó

Huellas de `tabla_pozos.csv` (`ea6b1ec6…`) y de `predicciones.csv` (`d982059c…`, sello `09_apertura.json`). MAE de control de la referencia (a): 13.087,44 m³. Se recalcularon, desde las predicciones de la etapa 9 y sus ensayos de 2023:

- bandas de error de la §3 (±25 %, ±50 %, más del doble o menos de la mitad) y compresión por quinto de Q12;
- sesgo por año de los seis modelos de la §4 (2023 del ensayo, 2024–2025 de la prueba);
- rama relativa de la §5.2 (493 pozos, correlación −0,4451, medianas 1,155 y 1,269, cinco quintiles);
- los 9 pozos de rama > 4477 m y el MAE de siete modelos (§5.3);
- operadoras y sus seis bootstrap por PAD (§6), respaldo y sus dos bootstrap (§7), meses en cero (§8);
- subgrupo de 254 pozos típicos (§1 y §13);
- P3 de la referencia, reentrenada con 2016–2024 (§11): 14.853,49 → 13.590,50 m³ (−1.262,99) y 97 → 55 pozos por respaldo.

Además se revisaron los cuatro scripts originales (protocolo, controles internos y ausencia de fuga de la prueba en la partición aleatoria) y se contrastaron las tablas de permutación, partición y P3 con sus CSV.

## 2. Resultado

**Todas las cifras del documento se reprodujeron**, sin diferencias de redondeo. Las tablas de permutación (§9), partición aleatoria frente a temporal (§10) y P3 (§11) coinciden exactamente con `10_permutacion_*.csv`, `10_particion_resumen_todos.csv` y `10_p3*.csv`, incluido el 32 % final (3.620 / 11.306). Los controles internos de los scripts están bien puestos.

## 3. Hallazgos (redacción y trazabilidad; ninguna cifra cambia)

1. La §2 decía que todos los scripts verifican las tres huellas. En realidad los tres que reentrenan verifican tabla y configuración pero no leen `predicciones.csv`, y `10_analisis_errores.py` verifica tabla y predicciones contra el sello pero no lee la configuración. Claude confirmó y corrigió la §2.
2. Las tablas [V] de compresión por quinto (§3) y de los 254 pozos típicos (§1/§13) no tenían archivo propio. Claude agregó `src/10_tablas_complementarias.py`, que guarda `10_compresion_quintiles.csv` y `10_subgrupo_tipico.csv`; ambos CSV coinciden con el recálculo de OpenCode.
3. §8: el Q12 por metro del pozo 164941 es 11,7 veces la mediana (163,17 / 13,9), no exactamente doce. Corregido a «unas doce veces (11,7)».

## 4. Cierre

Claude confirmó los tres hallazgos, aplicó las correcciones, cerró la etapa en `ESTADO_ETAPAS.md` y la bitácora y regeneró el PDF `entregas/10_analisis_de_errores.pdf` (1,9 MB). OpenCode regeneró `INDICE_TFI.html`. No cambió ninguna cifra, regla, huella ni decisión.

**Uso de IA (consigna §8):** OpenCode (Hy4, Tencent) · revisión cruzada · etapa 10 · recalculó todas las tablas con código propio y revisó los scripts · Claude (autor) confirmó los hallazgos y aplicó las correcciones · Lucila aprobó las correcciones y el cierre.

Archivos de esta revisión: `verificar_etapa10.py` y `10_log_verificacion.txt`.
