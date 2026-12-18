---
title: "Etapa 8 · Adenda del router: grupos de enrutamiento probados y modelo único congelado"
subtitle: "TFI · Producción de petróleo del primer año (Q12) de pozos horizontales nuevos de Vaca Muerta"
---

**Universidad Nacional de Cuyo · Facultad de Ingeniería · Diplomatura de Posgrado en Inteligencia Artificial**

**Estudiante:** Lucila Moreno · **Tutor:** Reynier Leyva La O

**Fecha:** 19/11/2026, durante la etapa 8 · **Datos usados para decidir:** solo los pliegues internos 2021 (A) y 2022 (B) · **Validación 2023:** no se usó para decidir · **Prueba 2024–2025:** cerrada, no se usó.

> **Declaración de uso de IA generativa (consigna §8).** Esta adenda y los scripts `src/router_01_diagnostico.py`, `src/router_02_pliegues.py`, `src/router_02_configuraciones.py` y `src/router_03_grupos.py` fueron generados con IA generativa (Claude, Anthropic), a partir del pedido del tutor de evaluar un enrutador por tipo de pozo y de las indicaciones de la estudiante del 19/11/2026. Las predicciones de los árboles y de los modelos fundacionales en los pliegues las corrió la estudiante en Google Colab. Las cifras de esta adenda salen de los CSV de `resultados/router/` y se verificaron al correr los scripts. La estudiante es responsable de su pertinencia.

**Marcas:** [V] verificado con los datos; [S] supuesto o criterio propio; [D] decisión de la estudiante.

## 1. Qué es esta adenda

Un **router** (enrutador) asigna a cada pozo el candidato que mejor funciona en su grupo, en lugar de usar un solo modelo para todos. Esta adenda registra qué agrupamientos se probaron, con qué regla y qué se congeló. El diseño congelado (versión 2) y las adendas 01 y 03 **no se editan**.

Todas las decisiones de esta adenda se toman con los dos pliegues internos del diseño §6.3 (ajuste 2016–2020 → evaluación 2021; ajuste 2016–2021 → evaluación 2022), con los hiperparámetros ya congelados en la etapa 8, las cinco semillas y la adenda 01. **Ninguna decisión usa la validación 2023 ni la prueba 2024–2025** [V].

## 2. Regla (escrita antes de correr `router_03_grupos.py`)

1. **Comparador:** el **mejor candidato único**, es decir, el de menor MAE con todos los pozos de los pliegues. En la evaluación cruzada es TabPFN (b) en el pliegue 2021 (regla aprendida en 2022) y TabPFN (a) en 2022 (regla aprendida en 2021): **MAE cruzado 8.765,5 m³** [V]. Con los dos pliegues juntos, el mejor único es **TabPFN (a)**. No se compara contra la referencia global.
2. **Criterio de un candidato en un grupo:** MAE promedio de los pliegues con que se aprende la regla (en cada pliegue, promedio de las cinco semillas). Empates: el más simple según el orden del diseño §9.
3. **Evaluación cruzada (la que decide):** la regla aprendida en un pliegue se mide en el otro; MAE = promedio de los dos pliegues.
4. **Bootstrap pareado por PAD:** 2000 réplicas, semilla 2026, estratificado por pliegue (45 PAD en 2021 y 57 en 2022). IC 95 % percentil de MAE(router) − MAE(mejor único). Un router **supera** al comparador solo si el intervalo queda entero por debajo de 0.
5. **Grupos chicos:** un grupo con menos de 10 pozos en los pliegues con que se aprende la regla no tiene candidato propio y usa el mejor único. Los grupos con menos de 30 pozos en algún pliegue se marcan como inestables.
6. **Decisión:** si ningún router supera al mejor candidato único, **no hay router útil** y se congela el mejor candidato único aprendido con los dos pliegues.

## 3. Configuraciones probadas

Se probaron **7 configuraciones de router** en total, todas con los mismos pliegues [V]:

| # | Configuración | Script | Grupos |
|---:|---|---|---|
| 1 | (a) Referencia global (a) | `router_02_configuraciones.py` | — (línea de base) |
| 2 | (b) Enrutador por rama | `router_02_configuraciones.py` | rama > 3143 m / ≤ 3143 m |
| 3 | (c) Cascada | `router_02_configuraciones.py` | rama |
| 4 | (d1) Ensamble de 3, pesos iguales | `router_02_configuraciones.py` | — |
| 5 | (d2) Ensamble de 3, inverso del MAE | `router_02_configuraciones.py` | — |
| 6 | **(e) Enrutador por operadora** | `router_03_grupos.py` | YPF (107 / 122 pozos) / resto (64 / 78) |
| 7 | **(f) Enrutador por tipo de terminación** (exploración) | `router_03_grupos.py` | Tapón disparo (130 / 160), Punzado (35 / 34), Camisas y punzados (6 / 6) |

El mejor candidato único (configuración (i) de `router_02`) es el comparador y no se cuenta como configuración probada. Los grupos de (e) y (f) se eligieron después de ver el diagnóstico descriptivo de la validación 2023 (`diagnostico_grupos.csv`, §7.3 de `08_seleccion.md`): aunque la decisión se toma con los pliegues, la elección de qué grupos probar es posterior a ver la validación, y una mejora habría sido evidencia más débil [S].

## 4. Resultados (evaluación cruzada, pliegues 2021 y 2022) [V]

| Configuración | MAE cruzado (m³) | Diferencia con el mejor único | IC 95 % | Réplicas en que el router gana | ¿Supera? |
|---|---:|---:|---|---:|---|
| Mejor candidato único (comparador) | 8.765,5 | — | — | — | — |
| (b) Enrutador por rama (`router_02`) | 8.779,1 | +13,7 | [−115,7; +146,4] | 39 % | no |
| (d1) Ensamble, pesos iguales (`router_02`) | 8.601,3 | −164,2 | [−582,5; +260,3] | 77 % | no |
| (d2) Ensamble, inverso del MAE (`router_02`) | 8.598,1 | −167,4 | [−576,7; +249,3] | 78 % | no |
| **(e) Enrutador por operadora** | 9.019,3 | **+253,8** | [−199,3; +674,7] | 13 % | no |
| **(f) Enrutador por tipo de terminación** | 8.658,2 | **−107,3** | [−245,4; +19,9] | 95 % | no |

(La cascada (c) da lo mismo que el enrutador por rama.)

**Reglas aprendidas** (`router_03_grupos_reglas.csv`):

- **(e) Operadora.** Con 2021: YPF → Ridge (a), resto → TabPFN (a). Con 2022: TabPFN (b) para todos. El candidato de YPF cambia de un pliegue al otro, y aplicar lo aprendido en un año al otro **empeora** el MAE en YPF (+416 m³). Separar por operadora no ayuda: TabPFN ya acierta mejor en YPF sin enrutar.
- **(f) Tipo de terminación.** Con 2021: Punzado → TabICL (b), Tapón disparo → TabPFN (a). Con 2022: Punzado → TabPFN (a), Tapón disparo → TabPFN (b). La mejora se concentra en Punzado (−498 m³ [−1.108; +84], 35 y 34 pozos) y el intervalo total roza el cero sin cruzarlo del lado bueno. «Camisas y punzados» (6 pozos por pliegue) usa siempre el mejor único. **Es exploración**: el candidato elegido por grupo no se repite entre pliegues y los grupos son chicos.

**Lectura.** Ningún agrupamiento le gana al mejor modelo único de forma demostrable. El de operadora es peor (el router gana en solo el 13 % de las réplicas). El de tipo de terminación es el más cercano, pero mejora 107 m³ por pozo (1,2 %) con un intervalo que incluye el 0 y una regla que cambia de un año al otro: es el patrón esperable cuando el router aprende ruido de un pliegue. Los ensambles de `router_02` tampoco superan al mejor único.

## 5. Decisión

**No hay router útil** con los grupos probados (rama, operadora y tipo de terminación). Según la regla del §2, paso 6, **se congela el mejor candidato único aprendido con los dos pliegues: TabPFN (a) para todos los pozos**, con pesos v2, valores por defecto y semillas 0 a 4 (adenda 03) [D].

**Relación con la selección de la etapa 8.** La regla de selección del diseño (§9), aplicada en la validación 2023, eligió la **referencia por área (a)**, porque la ventaja de TabPFN (a) en 2023 (9.477 frente a 10.698 m³; diferencia −1.222 [−2.949; +411]) no es significativa (`08_seleccion.md`, §4). En los pliegues 2021–2022, el router no supera a TabPFN (a). **Esta adenda no modifica `config/08_modelo_final.json`** (sigue fijando la referencia (a)). Decisión con el tutor del 19/11/2026: **la referencia (a) es el modelo principal de la etapa 9 y TabPFN (a) el secundario a informar**, con su intervalo bootstrap. `config/08_modelo_final.json` no se modifica.

## 6. Archivos y huellas SHA-256

| Archivo | SHA-256 |
|---|---|
| `src/router_02_configuraciones.py` | `dedaa8b30b98ef7e34e7f8f3c7bc25d1064c31855f701557bb7cbdac3d2aa01d` |
| `src/router_03_grupos.py` | `b83d2ebd26c98a8cde3bd3ec23530579a32fd1e3be0fa31160cc14fc01f05ccd` |
| `resultados/router/router_02_resumen.json` | `41e65670ecb8328daec1918a9f1a91a114892875ce547c745afb6f450d4427ad` |
| `resultados/router/router_03_resumen.json` | `b4b03fc004e34a20ceac94365fd5354f621e81197f9c7dccf3c8a2bc768a344f` |
| `resultados/router/router_03_grupos_mae.csv` | `5d7ac039f6c53c71b1a4db69fb2ef1c217fbf98ce85cedc46a5bd186e641c7f3` |
| `resultados/router/router_03_grupos_bootstrap.csv` | `38f5970be412489c639a923f6ce746377a112c3b4085f0097e1756f8814ed01e` |
| `resultados/router/router_03_grupos_reglas.csv` | `fd8e4701185fa12f4b79d49c9a3d55d47c95e8f6fecb75521875f262e9e9264f` |
| `resultados/router/router_pliegues_tabpfn_a.csv` | `64b04c85d96f2440c5a631655d31ad0a11d737fb5b2362edb346dfe6f5d0f1ba` |
| `resultados/router/router_pliegues_tabpfn_b.csv` | `8713b463dd2acc2a5f87f9640026ca36c0499ce02785b43ee4b3bea907386786` |
| `datos/procesados/tabla_pozos.csv` (solo para el tipo de terminación) | `ea6b1ec62c65bf8ab7a665bfe48e742d2ecf6482027de26c733e667b5584355f` |

La huella de esta adenda está en `08_router_adenda.sha256` y en `ESTADO_ETAPAS.md`. Las predicciones de los doce candidatos en los pliegues (`router_pliegues_*.csv`) no se reentrenaron para esta adenda.
