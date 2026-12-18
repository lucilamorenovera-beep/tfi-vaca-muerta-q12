"""Descarga los pesos v2 de TabPFN al construir la imagen (así el servicio arranca sin red)."""
import numpy as np
from tabpfn import TabPFNRegressor
from tabpfn.constants import ModelVersion

rng = np.random.default_rng(0)
X, y = rng.normal(size=(50, 3)), rng.normal(size=50)
m = TabPFNRegressor.create_default_for_version(ModelVersion.V2, random_state=0)
m.fit(X, y)
m.predict(X[:2])
print("[OK] pesos v2 de TabPFN descargados")
