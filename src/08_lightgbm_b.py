"""
Etapa 8 — LightGBM (forma b: log(Q12 / rama) × rama), evaluación en validación 2023
TFI Vaca Muerta — Lucila Moreno (código generado con IA, Claude; ver declaración en 08_seleccion.md)

Mismo modelo y misma lista congelada que la etapa 7 (diseño §6.3: num_leaves ∈ {7; 15; 31} ×
n_estimators ∈ {300; 600}; fijos learning_rate = 0,03, min_child_samples = 20, subsample = 0,8
con subsample_freq = 1, colsample_bytree = 0,8; semillas 0 a 4, §6.4), con la forma (b) del
objetivo (§3.2). `deterministic=True`, `force_row_wise=True` y un solo hilo, como en la etapa 7.
Los hiperparámetros se eligen de nuevo para la forma (b), con los mismos pliegues 2021 y 2022.

Necesita lightgbm.csv (etapa 7) para comparar con la forma (a) (P2).
Archivos de salida con el prefijo «lightgbm_b».

Uso:  python src/08_lightgbm_b.py          (desde la carpeta vm/, o con VM_BASE=<ruta a vm>)
"""
import importlib.util
from pathlib import Path

import lightgbm
from lightgbm import LGBMRegressor

_spec = importlib.util.spec_from_file_location("comun8", Path(__file__).with_name("08_comun.py"))
comun = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(comun)

GRILLA = [{"num_leaves": nl, "n_estimators": ne} for nl in (7, 15, 31) for ne in (300, 600)]


def crear_estimador(params, semilla):
    return LGBMRegressor(learning_rate=0.03, min_child_samples=20, subsample=0.8,
                         subsample_freq=1, colsample_bytree=0.8, random_state=semilla,
                         deterministic=True, force_row_wise=True, n_jobs=1, verbose=-1,
                         **params)


if __name__ == "__main__":
    comun.correr_arbol_b("lightgbm (b)", "lightgbm_b", "lightgbm (a)", crear_estimador, GRILLA,
                         extra_versiones={"lightgbm": lightgbm.__version__})
