# Revisión cruzada de la etapa 9: OpenCode (Hy4, Tencent)

**Fecha:** 20/11/2026 · **Pedido:** devolución del tutor del 17/11 (contrastar lo que genera Claude) y pendiente de `ESTADO_ETAPAS.md` ("revisión cruzada de la etapa 9 con OpenCode/Hy4: revisar `09_prueba.py` y recalcular P1 desde `predicciones.csv`").
**Cómo se trabajó:** código propio (sin importar los scripts del proyecto), ejecutado en Python 3.14.7 con numpy 2.5.4 y pandas 3.1.1. Autor de los entregables: Claude (Anthropic); la revisión la hizo OpenCode/Hy4 y Lucila decide qué correcciones se aplican.

## 1. Código revisado (`vm/src/09_prueba.py`)

Controles que cumplen el protocolo del diseño §10:

- verifica la huella SHA-256 de `config/08_modelo_final.json` y de `tabla_pozos.csv` antes de leer (`leer_config`, `leer_tabla`);
- borra `q12_m3` y `q12_por_m` de los 619 pozos de prueba **antes** de cualquier cálculo (`leer_tabla`); en el ensayo descarta directamente las filas de prueba;
- `--abrir-prueba` exige ensayo aprobado con los doce modelos, la misma configuración, la misma plataforma y las mismas versiones de scikit-learn, LightGBM, TabPFN y TabICL; importa los paquetes **antes** de leer los Q12 (`fabricas` en `modo_prueba`);
- predice los 619 pozos, recién después lee los observados y escribe el sello `09_apertura.json` en estado `abierta`, que al terminar pasa a `completada` con la huella de `predicciones.csv`; si el sello existe, se niega a correr salvo con `--reejecucion "motivo"`;
- el resultado principal P1 es `MAE(candidato) − MAE(referencia (a))` con bootstrap por PAD (2000 réplicas, semilla 2026), coherente con la corrección de la configuración del 20/11;
- la referencia se recalcula con los 987 pozos de 2016–2023 (la adenda 01 no la cambia) y los modelos con aleatoriedad usan las semillas 0 a 4; el ajuste de los modelos excluye los pozos con `arranque_irregular` (978 pozos).

No se encontraron problemas de fuga de información ni de cálculo en el script. El ensayo quedó aprobado (`09_ensayo.json`: `aprobado: true`) y los doce MAE reproducen la etapa 8 con diferencia 0,00 m³ (`09_ensayo_vs_etapa8.csv`).

## 2. Recálculo independiente desde `predicciones.csv` [V]

| Control | Resultado |
|---|---|
| SHA-256 de `predicciones.csv` | `d982059c682c…`, idéntico al de `09_apertura.json` |
| Estructura | 27.236 filas = 12 modelos × (4 deterministas × 619 + 8 modelos × 5 semillas × 619); 619 pozos, solo 2024 (292) y 2025 (327) |
| Observados | 619 pozos coinciden con `tabla_pozos.csv`; diferencia máxima 0 m³ |
| MAE (total y por año) | 12 modelos × 3 períodos: diferencia máxima **0,00005 m³** frente a `09_metricas.csv` (redondeo) |
| P1, 11 comparaciones | diferencia puntual, IC 95 % y significancia idénticos a `09_bootstrap_vs_referencia.csv` (153 PAD, 2000 réplicas, semilla 2026) |
| TabPFN (a), secundario | −2.599,04 m³ [−3.590,90; −1.682,68], significativa, 5/5 semillas |
| Pozo 164860 | 23.362,705 m³ = mediana de los 12 pozos de EL TRAPIAL ESTE en 2016–2023 (el documento informa 23.362,70, por redondeo) |
| Referencia (a) | 126 pozos con respaldo, mediana general 33.822,83 m³; predicciones reconstruidas sin diferencia |
| P2 y subconjuntos | todas las cifras de `09_p2_forma_b_vs_a.csv` y `09_subconjuntos.csv` coinciden con las tablas del documento |

## 3. Hallazgos de redacción (no cambian ninguna cifra)

`09_prueba.md` dice en cinco lugares que **diez** de los once candidatos le ganan de forma significativa a la referencia (a). El CSV oficial muestra **nueve** significativos de once comparaciones: solo la referencia (b) y Ridge (a) cruzan el cero. El propio párrafo de la §3 se contradice al decir "diez de los once" y después "solo la referencia (b) y Ridge (a) cruzan el cero" (11 − 2 = 9). Lugares: §1 (línea 18), §3 (línea 54, dos veces), §4 (línea 72), §7 (línea 111), §8 (línea 128) y §9 (línea 135).

Además:
- §1: "por detrás de los once candidatos de aprendizaje" → la referencia (b) no es un modelo de aprendizaje y tiene MAE **mayor** que la principal (13.313,94 contra 13.087,44). Corresponde "los diez modelos de aprendizaje".
- §5 (línea 93): "Solo en Random Forest es significativo en el total" → la tabla de esa misma sección muestra que Ridge también lo es (−1.268 m³ [−1.848; −782]). Conviene aclarar "entre los modelos flexibles, solo Random Forest".

**Correcciones aplicadas el 20/11/2026** (aviso de cambio en etapa terminada y aprobación de Lucila): se reemplazó "diez" por "nueve" en los seis lugares señalados, se ajustó §1 ("los diez modelos de aprendizaje") y §5 (se aclara que Ridge también es significativo y que entre los flexibles solo lo es Random Forest), y se precisó §7 ("nueve de los once le ganan de forma significativa; diez tienen menor MAE"). Lucila pidió **no regenerar el PDF** desde OpenCode y que se lo pidiera a Claude: Claude lo regeneró el 20/11 con el formato del proyecto (8 páginas, 727 KB; verificado: dice «nueve de los once» y ya no «diez de los once»). Ninguna cifra, regla, huella ni decisión cambió.

## 4. Conclusión

Las cifras oficiales de la etapa 9 son correctas y reproducibles de forma independiente. La única observación fue de redacción: el conteo de modelos significativos, ya corregido en `09_prueba.md`. No hay cambios en métricas, hiperparámetros, huellas ni decisiones. El PDF de la etapa 09 ya fue regenerado por Claude con el formato del proyecto.

**Uso de IA (consigna §8):** OpenCode (modelo Hy4, Tencent) · revisión cruzada y recálculo · etapa 9 · revisó `09_prueba.py`, recalculó MAE, P1 y bootstrap desde `predicciones.csv` y contrastó con los archivos oficiales · Claude (autor) y Lucila deciden si se aplican las correcciones de redacción propuestas.
