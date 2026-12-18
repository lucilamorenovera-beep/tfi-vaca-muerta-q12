"""
Etapa 11 — Prototipo: prepara los datos del modelo final
TFI Vaca Muerta — Lucila Moreno (código generado con IA, Claude; ver declaración en README.md)

Lee vm/datos/procesados/tabla_pozos.csv (verifica su SHA-256 con la de la etapa 4) y guarda en
prototipo/datos/pozos_2016_2025.csv solo las columnas que usa el prototipo: identificación,
partición, las 14 entradas del diseño, Q12 y la bandera de arranque irregular (adenda 01).
Escribe también la huella SHA-256 del archivo nuevo.

Uso (desde vm/prototipo/):  python preparar_datos.py
"""
import hashlib
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).resolve().parent
TABLA = AQUI.parent / "datos" / "procesados" / "tabla_pozos.csv"
SHA_TABLA = "ea6b1ec62c65bf8ab7a665bfe48e742d2ecf6482027de26c733e667b5584355f"   # etapa 4
SALIDA = AQUI / "datos" / "pozos_2016_2025.csv"

COLUMNAS = ["idpozo", "particion", "anio_primera_produccion",
            "x_lon", "y_lat", "rama_m", "etapas", "arena_t", "agua_m3", "presion_psi",
            "etapas_por_1000m", "arena_t_m", "agua_m3_m",
            "area", "operadora", "tipo_terminacion", "q12_m3", "arranque_irregular"]

if __name__ == "__main__":
    huella = hashlib.sha256(TABLA.read_bytes()).hexdigest()
    assert huella == SHA_TABLA, f"La tabla no es la de la etapa 4 (SHA-256 {huella})"
    print(f"[OK] tabla_pozos.csv verificada ({huella[:8]}…)")
    d = pd.read_csv(TABLA, encoding="utf-8-sig")[COLUMNAS]
    assert len(d) == 1606, len(d)
    SALIDA.parent.mkdir(exist_ok=True)
    d.to_csv(SALIDA, index=False, encoding="utf-8")
    h = hashlib.sha256(SALIDA.read_bytes()).hexdigest()
    SALIDA.with_suffix(".sha256").write_text(f"{h}  {SALIDA.name}\n")
    print(f"[OK] {SALIDA.name}: {len(d)} pozos × {len(COLUMNAS)} columnas; SHA-256 {h}")
