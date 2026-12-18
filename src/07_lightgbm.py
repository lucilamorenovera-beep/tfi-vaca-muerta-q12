"""
Etapa 7 — LightGBM (forma a: log(Q12)), evaluación en validación 2023
TFI Vaca Muerta — Lucila Moreno (código generado con IA, Claude; ver declaración en 07_arboles.md)

LightGBM es una implementación de boosting de árboles (M4, Parte 5): arma árboles chicos uno
detrás de otro y cada uno corrige el error de los anteriores, con un paso pequeño
(`learning_rate`). No se vio por nombre en clase.

Lista de hiperparámetros congelada (diseño §6.3): num_leaves ∈ {7; 15; 31} ×
n_estimators ∈ {300; 600}; fijos learning_rate = 0,03, min_child_samples = 20,
subsample = 0,8 con subsample_freq = 1, colsample_bytree = 0,8. Semillas 0 a 4 (§6.4).
`deterministic=True`, `force_row_wise=True` y un solo hilo, para que la misma semilla dé el
mismo resultado en cada corrida. El flujo completo está en 07_comun.py. Archivos de salida
con el prefijo «lightgbm».

Uso:  python src/07_lightgbm.py          (desde la carpeta vm/, o con VM_BASE=<ruta a vm>)
"""
import importlib.util
from pathlib import Path

import lightgbm
from lightgbm import LGBMRegressor

_spec = importlib.util.spec_from_file_location("comun", Path(__file__).with_name("07_comun.py"))
comun = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(comun)

GRILLA = [{"num_leaves": nl, "n_estimators": ne} for nl in (7, 15, 31) for ne in (300, 600)]


def crear_estimador(params, semilla):
    return LGBMRegressor(learning_rate=0.03, min_child_samples=20, subsample=0.8,
                         subsample_freq=1, colsample_bytree=0.8, random_state=semilla,
                         deterministic=True, force_row_wise=True, n_jobs=1, verbose=-1,
                         **params)


if __name__ == "__main__":
    comun.correr_modelo("lightgbm (a)", "lightgbm", crear_estimador, GRILLA,
                        extra_versiones={"lightgbm": lightgbm.__version__})
