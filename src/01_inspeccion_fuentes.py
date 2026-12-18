"""Etapa 1: inspección de las fuentes originales.

Qué hace:
  1. Calcula tamaño y SHA-256 de cada CSV original y los compara con los
     registrados en la descarga (fuente.json).
  2. Lee una muestra cruda (primeros bytes) para identificar codificación y
     separador.
  3. Lee cada archivo completo con pandas y arma un perfil por columna:
     tipo, nulos, valores distintos, mínimo, máximo y un ejemplo.
  4. Guarda el perfil en vm/documentacion/01_perfil_columnas.csv. Ese perfil
     es la base del diccionario de datos (diccionario.csv).

No modifica los originales: solo los lee.

Uso (desde la carpeta vm/):
    python src/01_inspeccion_fuentes.py

Generado con IA (Claude, Anthropic) para el TFI; ver bitacora.md.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd

VM = Path(__file__).resolve().parents[1]
ORIGINALES = VM / "datos" / "originales"
DOC = VM / "documentacion"

ARCHIVOS = {
    "produccion": ORIGINALES / "noconv.csv",
    "fractura": ORIGINALES / "fractura.csv",
}


def sha256(ruta: Path, bloque: int = 1 << 20) -> str:
    """Huella SHA-256 del archivo, leído por bloques para no cargarlo entero."""
    h = hashlib.sha256()
    with ruta.open("rb") as fh:
        while chunk := fh.read(bloque):
            h.update(chunk)
    return h.hexdigest()


def muestra_cruda(ruta: Path, n_bytes: int = 400) -> dict:
    """Primeros bytes del archivo: sirve para ver BOM, separador y formato."""
    crudo = ruta.read_bytes()[:n_bytes]
    tiene_bom = crudo.startswith(b"\xef\xbb\xbf")
    primera_linea = crudo.decode("utf-8-sig", errors="replace").splitlines()[0]
    separadores = {sep: primera_linea.count(sep) for sep in [",", ";", "\t", "|"]}
    return {
        "bom_utf8": tiene_bom,
        "separador_probable": max(separadores, key=separadores.get),
        "conteo_separadores_encabezado": separadores,
    }


def perfil(df: pd.DataFrame, nombre: str) -> pd.DataFrame:
    """Una fila por columna con estadísticas simples."""
    filas = []
    for col in df.columns:
        s = df[col]
        no_nulos = s.dropna()
        es_num = pd.api.types.is_numeric_dtype(s)
        filas.append(
            {
                "archivo": nombre,
                "columna": col,
                "tipo_pandas": str(s.dtype),
                "nulos": int(s.isna().sum()),
                "pct_nulos": round(100 * s.isna().mean(), 2),
                "distintos": int(s.nunique(dropna=True)),
                "minimo": no_nulos.min() if es_num and len(no_nulos) else "",
                "maximo": no_nulos.max() if es_num and len(no_nulos) else "",
                "ejemplo": no_nulos.iloc[0] if len(no_nulos) else "",
            }
        )
    return pd.DataFrame(filas)


def main() -> None:
    fuente = json.loads((DOC / "fuente.json").read_text(encoding="utf-8"))
    esperado = {a["archivo_local"].split("/")[-1]: a["sha256"] for a in fuente["archivos"]}

    perfiles = []
    for nombre, ruta in ARCHIVOS.items():
        print(f"\n=== {nombre}: {ruta.name} ===")
        huella = sha256(ruta)
        ok = huella == esperado.get(ruta.name)
        print(f"tamaño: {ruta.stat().st_size:,} bytes")
        print(f"SHA-256: {huella} -> {'coincide' if ok else 'NO COINCIDE'} con fuente.json")
        print("muestra cruda:", muestra_cruda(ruta))

        # utf-8-sig quita el BOM del primer nombre de columna.
        df = pd.read_csv(ruta, sep=",", encoding="utf-8-sig", low_memory=False)
        print(f"filas: {len(df):,} | columnas: {df.shape[1]} | pozos (idpozo): {df['idpozo'].nunique():,}")
        perfiles.append(perfil(df, ruta.name))

    salida = DOC / "01_perfil_columnas.csv"
    pd.concat(perfiles).to_csv(salida, index=False, encoding="utf-8")
    print(f"\nPerfil guardado en {salida}")


if __name__ == "__main__":
    main()
