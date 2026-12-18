"""Lectura común para las figuras de defensa (etapas 1–5).
Protección de la prueba: los objetivos de 2024–2025 se borran al leer la tabla."""
import os
from pathlib import Path
import pandas as pd
BASE = os.environ.get("VM_DIR", str(Path(__file__).resolve().parents[2]))
def tabla():
    t = pd.read_csv(f"{BASE}/datos/procesados/tabla_pozos.csv")
    t.loc[t.particion == "prueba", ["q12_m3", "q12_por_m", "meses_cero"]] = float("nan")
    return t
