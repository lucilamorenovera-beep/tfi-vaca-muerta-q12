"""
Etapa 8 — TabPFN v2, formas (a) y (b), evaluación en validación 2023 (adenda 03)
TFI Vaca Muerta — Lucila Moreno (código generado con IA, Claude; ver declaración en 08_seleccion.md)

TabPFN es un transformer preentrenado con millones de tablas sintéticas (Hollmann et al., Nature,
2025). No ajusta pesos con nuestros datos: recibe los pozos de entrenamiento como contexto y
predice los nuevos en una sola pasada (in-context learning).

Adenda 03 (19/11/2026): pesos v2 (ModelVersion.V2, licencia Prior Labs = Apache 2.0 con
atribución), valores por defecto del paquete, sin búsqueda de hiperparámetros; semillas 0 a 4
(random_state); categóricas como categóricas (codificación ordinal + categorical_features_indices),
sin one-hot, sin imputar ni escalar; predicción = mediana (output_type="median") sobre el log.
Pozos con arranque_irregular fuera del contexto (adenda 01). Se corre en Google Colab.

Archivos de salida con los prefijos «tabpfn_a» y «tabpfn_b».

Uso:  python src/08_tabpfn.py     (desde vm/; necesita `pip install tabpfn`)
"""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
from importlib.metadata import version as _version

import tabpfn  # noqa: F401  (el paquete no siempre expone __version__)
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.preprocessing import OrdinalEncoder
from tabpfn import TabPFNRegressor
from tabpfn.constants import ModelVersion

_spec = importlib.util.spec_from_file_location("comun8", Path(__file__).with_name("08_comun.py"))
comun = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(comun)
CATS = comun.CATEGORICAS


class TabPFNv2(BaseEstimator, RegressorMixin):
    """Envoltorio: codifica las categóricas como enteros (aprendidos con el entrenamiento; una
    categoría no vista queda como faltante) e indica a TabPFN cuáles son categóricas."""

    def __init__(self, random_state=0):
        self.random_state = random_state

    def fit(self, X, y):
        X = pd.DataFrame(X)
        self.cols_ = list(X.columns)
        self.cat_idx_ = [self.cols_.index(c) for c in CATS]
        self.enc_ = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=np.nan,
                                   encoded_missing_value=np.nan).fit(X[CATS].astype(str))
        self.modelo_ = TabPFNRegressor.create_default_for_version(
            ModelVersion.V2, random_state=self.random_state,
            categorical_features_indices=self.cat_idx_)
        self.modelo_.fit(self._num(X), np.asarray(y))
        return self

    def _num(self, X):
        X = pd.DataFrame(X, columns=self.cols_).copy()
        X[CATS] = self.enc_.transform(X[CATS].astype(str))
        return X.astype(float).values

    def predict(self, X):
        return np.asarray(self.modelo_.predict(self._num(X), output_type="median"), dtype=float)


def crear_estimador(params, semilla):
    return TabPFNv2(random_state=semilla)


if __name__ == "__main__":
    try:
        import torch
        disp = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu"
        v_torch = torch.__version__
    except Exception:
        disp, v_torch = "desconocido", "desconocido"
    print(f"[OK] tabpfn {_version('tabpfn')} · pesos v2 · dispositivo: {disp}")
    comun.correr_fundacional("tabpfn", crear_estimador,
                             extra_versiones={"tabpfn": _version('tabpfn'), "pesos_tabpfn": "v2",
                                              "torch": v_torch, "dispositivo": disp})
