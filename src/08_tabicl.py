"""
Etapa 8 — TabICLv2, formas (a) y (b), evaluación en validación 2023 (adenda 03)
TFI Vaca Muerta — Lucila Moreno (código generado con IA, Claude; ver declaración en 08_seleccion.md)

TabICL es un transformer preentrenado con tablas sintéticas (Qu et al., INRIA, 2026), de código y
pesos abiertos (licencia BSD 3-Clause). Igual que TabPFN, usa los pozos de entrenamiento como
contexto y no ajusta pesos con nuestros datos.

Adenda 03 (19/11/2026): checkpoint de regresión por defecto del paquete, valores por defecto, sin
búsqueda de hiperparámetros; semillas 0 a 4 (random_state); las categóricas entran como texto y
el modelo las codifica solo; sin one-hot, sin imputar ni escalar; predicción por defecto del
paquete. Pozos con arranque_irregular fuera del contexto (adenda 01). Se corre en Google Colab.

Archivos de salida con los prefijos «tabicl_a» y «tabicl_b».

Uso:  python src/08_tabicl.py     (desde vm/; necesita `pip install tabicl`)
"""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
from importlib.metadata import version as _version

import tabicl  # noqa: F401  (el paquete no siempre expone __version__)
from sklearn.base import BaseEstimator, RegressorMixin
from tabicl import TabICLRegressor

_spec = importlib.util.spec_from_file_location("comun8", Path(__file__).with_name("08_comun.py"))
comun = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(comun)
CATS = comun.CATEGORICAS


class TabICLv2(BaseEstimator, RegressorMixin):
    """Envoltorio: pasa un DataFrame con las categóricas como texto (TabICL las detecta y codifica)."""

    def __init__(self, random_state=0):
        self.random_state = random_state

    def _df(self, X):
        X = pd.DataFrame(X).copy()
        for c in CATS:                       # texto con dtype object (pandas 2 y 3)
            X[c] = X[c].astype(str).astype(object)
        num = [c for c in X.columns if c not in CATS]
        X[num] = X[num].astype(float)
        return X

    def fit(self, X, y):
        self.modelo_ = TabICLRegressor(random_state=self.random_state)
        self.modelo_.fit(self._df(X), np.asarray(y))
        return self

    def predict(self, X):
        return np.asarray(self.modelo_.predict(self._df(X)), dtype=float)


def crear_estimador(params, semilla):
    return TabICLv2(random_state=semilla)


if __name__ == "__main__":
    try:
        import torch
        disp = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu"
        v_torch = torch.__version__
    except Exception:
        disp, v_torch = "desconocido", "desconocido"
    print(f"[OK] tabicl {_version('tabicl')} · dispositivo: {disp}")
    comun.correr_fundacional("tabicl", crear_estimador,
                             extra_versiones={"tabicl": _version('tabicl'), "torch": v_torch,
                                              "dispositivo": disp})
