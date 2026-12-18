"""Lectura y guardado comunes para las figuras de los entregables (etapas 1–5).
Protección de la prueba: los objetivos de 2024–2025 se borran al leer la tabla."""
import os
from pathlib import Path
import hashlib
import pandas as pd
import matplotlib.pyplot as plt
BASE = os.environ.get("VM_DIR", str(Path(__file__).resolve().parents[2]))
SALIDA = os.environ.get("SALIDA_RESULTADOS", f"{BASE}/resultados")
HUELLAS = {
    "datos/originales/noconv.csv": "61cecc31c8dd81fd474c4094f2605b2b01b5a5d157e2089db7f3c548c410deae",
    "datos/originales/fractura.csv": "e9129625c77d080bee9613bf6adaecef089890b112377813f4bdcd952fa5db88",
    "datos/procesados/tabla_pozos.csv": "ea6b1ec62c65bf8ab7a665bfe48e742d2ecf6482027de26c733e667b5584355f",
}
def verificar(rel):
    h = hashlib.sha256(open(f"{BASE}/{rel}", "rb").read()).hexdigest()
    assert h == HUELLAS[rel], f"la huella de {rel} no coincide"
def tabla():
    verificar("datos/procesados/tabla_pozos.csv")
    t = pd.read_csv(f"{BASE}/datos/procesados/tabla_pozos.csv")
    t.loc[t.particion == "prueba", ["q12_m3", "q12_por_m", "meses_cero"]] = float("nan")
    return t
def guardar(fig, carpeta, nombre):
    d = f"{SALIDA}/{carpeta}"; os.makedirs(d, exist_ok=True)
    fig.savefig(f"{d}/{nombre}.png"); plt.close(fig)
fmt = lambda v: f"{v:,.0f}".replace(",", ".")
