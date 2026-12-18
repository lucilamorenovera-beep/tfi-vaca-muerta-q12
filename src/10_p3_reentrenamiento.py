"""
Etapa 10 — P3 (opcional, diseño §11): ¿conviene reentrenar cada año?
TFI Vaca Muerta — Lucila Moreno (código generado con IA, Claude; ver declaración en 10_analisis_errores.md)

Para los 327 pozos de 2025 se comparan dos versiones de cada modelo, con los mismos
hiperparámetros fijados en la etapa 8 (no se elige nada):

  sin reentrenar   entrenado con 2016–2023 (el de la etapa 9)
  reentrenado      entrenado con 2016–2024 (suma los 292 pozos de 2024)

Diferencia de MAE (reentrenado − sin reentrenar) con bootstrap por PAD sobre los pozos de 2025
(2000 réplicas, default_rng(2026); en los modelos con semillas se promedian los MAE de las cinco).
Se hace después de la prueba principal y no modifica sus resultados (diseño §11). Los pozos de
2024 sí se usan para entrenar: la prueba ya se abrió y esto no cambia ninguna elección.

Uso (desde vm/):
  python src/10_p3_reentrenamiento.py                              # ref_a, ridge_b, rf_a, rf_b
  python src/10_p3_reentrenamiento.py --modelos tabpfn_a --sufijo _tabpfn   (Colab)
Salidas: resultados/analisis/10_p3{sufijo}.csv
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd

_spec = importlib.util.spec_from_file_location("prueba09", Path(__file__).with_name("09_prueba.py"))
p9 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(p9)
c, c7 = p9.c, p9.c7

BASE = c7.BASE
CONFIG = BASE / "config/08_modelo_final.json"
SHA_CONFIG = "c13a7173550e0225fce4d3403dcd333f31466fa2428dbb1ed2d1e5c19173aeb0"
OUT = BASE / "resultados/analisis"
ETAPA9_2025 = {"referencia_por_area (a)": 14853, "ridge (b)": 11641}   # MAE 2025 de la etapa 9 (deterministas)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelos", default="ref_a,ridge_b,rf_a,rf_b")
    ap.add_argument("--sufijo", default="")
    a = ap.parse_args()
    assert hashlib.sha256(c7.SRC.read_bytes()).hexdigest() == c7.SHA_FILE.read_text().split()[0], "la tabla cambió"
    assert hashlib.sha256(CONFIG.read_bytes()).hexdigest() == SHA_CONFIG, "la configuración cambió"
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    df = pd.read_csv(c7.SRC)
    anio = df["anio_primera_produccion"]
    evaluar = df[anio == 2025].reset_index(drop=True)
    versiones = {"sin reentrenar (2016–2023)": df[anio <= 2023].reset_index(drop=True),
                 "reentrenado (2016–2024)": df[anio <= 2024].reset_index(drop=True)}
    print(f"[OK] Verificado · 2025: {len(evaluar)} pozos · ajustes: "
          + ", ".join(f"{k} {len(v)}" for k, v in versiones.items()))
    modelos = [p9.CORTOS[m] for m in a.modelos.split(",")]
    PRED = {}
    for nombre in modelos:
        for etiqueta, ajuste in versiones.items():
            P, _ = p9.predecir_todos(cfg, [nombre], ajuste, evaluar)
            PRED[(nombre, etiqueta)] = P[nombre]
    y = evaluar["q12_m3"].values
    bs = c.Bootstrap(evaluar)
    filas = []
    for nombre in modelos:
        A, B = PRED[(nombre, "sin reentrenar (2016–2023)")], PRED[(nombre, "reentrenado (2016–2024)")]
        mae_a, mae_b = np.abs(A - y[:, None]).mean(0).mean(), np.abs(B - y[:, None]).mean(0).mean()
        if nombre in ETAPA9_2025:
            assert abs(mae_a - ETAPA9_2025[nombre]) < 1, f"{nombre}: no reproduce la etapa 9 en 2025"
        f9 = BASE / "resultados/prueba/09_metricas.csv"
        if f9.exists():
            m9 = pd.read_csv(f9)
            v = m9[(m9["modelo"] == nombre) & (m9["periodo"] == "2025")]["mae_m3"].iat[0]
            print(f"{'[OK]' if abs(mae_a / v - 1) < 0.005 else '[AVISO]'} {c.ETIQ[nombre]} sin reentrenar "
                  f"{mae_a:,.1f} m³ · etapa 9 (2025) {v:,.1f} m³")
        r = bs.comparar(f"{nombre} reentrenado", B, f"{nombre} sin reentrenar", A)
        filas.append({"modelo": nombre, "n_pozos_2025": len(y), "semillas": A.shape[1],
                      "mae_sin_reentrenar_m3": mae_a, "mae_reentrenado_m3": mae_b,
                      "sesgo_sin_reentrenar_m3": float((A - y[:, None]).mean()),
                      "sesgo_reentrenado_m3": float((B - y[:, None]).mean()),
                      **{k: r[k] for k in ["diferencia_mae_m3", "ic95_inf_m3", "ic95_sup_m3", "significativa",
                                           "proporcion_replicas_a_mejor", "n_pad"]}})
    out = pd.DataFrame(filas)
    OUT.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT / f"10_p3{a.sufijo}.csv", index=False)
    print(out.round(1).to_string())


if __name__ == "__main__":
    main()
