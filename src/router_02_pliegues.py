"""
Router · Etapa 2, paso 1 — Predicciones de los 12 candidatos en los pliegues internos
TFI Vaca Muerta — Lucila Moreno (código generado con IA, Claude; declaración en
vm/documentacion/08_router_adenda.md, consigna §8).

Qué hace
- Reentrena los 12 candidatos de la etapa 8 en los dos pliegues internos del diseño §6.3:
    pliegue A: ajuste 2016-2020 -> evaluación 2021
    pliegue B: ajuste 2016-2021 -> evaluación 2022
  con los hiperparámetros CONGELADOS en la etapa 8 (no se busca nada nuevo), las semillas 0 a 4
  en los modelos con pasos aleatorios (diseño v2) y la adenda 01 (los pozos con
  arranque_irregular quedan fuera del ajuste, pero se evalúan). La referencia por área usa
  todos los pozos del ajuste, como en las etapas 5 y 8, con el respaldo de < 5 pozos.
- Guarda una fila por pozo × pliegue × semilla en resultados/router/router_pliegues_<prefijo>.csv.
- Controla que el MAE de cada pliegue y semilla coincida con el que la etapa 8 guardó en
  resultados/validacion/<prefijo>_hiperparametros_detalle.csv (o ridge_hiperparametros.csv).
  Referencia y Ridge no tienen pasos aleatorios: deben coincidir al centavo (si no, se detiene).
  Árboles y modelos fundacionales: se informa la diferencia (las versiones de las bibliotecas
  cambian el resultado; las cifras oficiales son las de Colab, como en las etapas 7 y 8).
- La validación 2023 y la prueba 2024-2025 no se usan: la lectura descarta la prueba y aquí
  solo se usan filas 2016-2022.

Uso (desde vm/):
    python src/router_02_pliegues.py                      # los 12 (necesita lightgbm, tabpfn, tabicl)
    python src/router_02_pliegues.py --modelos referencia ridge random_forest
    python src/router_02_pliegues.py --modelos lightgbm tabpfn tabicl     (Colab con GPU)
"""
import argparse
import importlib.util
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

SRC_DIR = Path(__file__).resolve().parent


def _cargar(nombre, archivo):
    spec = importlib.util.spec_from_file_location(nombre, SRC_DIR / archivo)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


c = _cargar("comun8", "08_comun.py")           # reutiliza 07_comun.py y 08_comun.py sin cambios
OUT_VAL = c.OUT
OUT = OUT_VAL.parent / "router"
OUT.mkdir(parents=True, exist_ok=True)

# Hiperparámetros congelados en la etapa 8 (vm/config/08_modelo_final.json, no se modifica)
CONGELADOS = {
    "ridge (a)": {"alpha": 100.0}, "ridge (b)": {"alpha": 100.0},
    "random_forest (a)": {"max_features": 0.33, "min_samples_leaf": 1},
    "random_forest (b)": {"max_features": 0.33, "min_samples_leaf": 5},
    "lightgbm (a)": {"num_leaves": 7, "n_estimators": 300},
    "lightgbm (b)": {"num_leaves": 7, "n_estimators": 300},
    "tabpfn (a)": {}, "tabpfn (b)": {}, "tabicl (a)": {}, "tabicl (b)": {},
}
FAMILIAS = {"referencia": ["referencia_por_area (a)", "referencia_por_area (b)"],
            "ridge": ["ridge (a)", "ridge (b)"],
            "random_forest": ["random_forest (a)", "random_forest (b)"],
            "lightgbm": ["lightgbm (a)", "lightgbm (b)"],
            "tabpfn": ["tabpfn (a)", "tabpfn (b)"],
            "tabicl": ["tabicl (a)", "tabicl (b)"]}
PREFIJO = {"referencia_por_area (a)": "referencia_a", "referencia_por_area (b)": "referencia_b",
           "ridge (a)": "ridge_a", "ridge (b)": "ridge_b",
           "random_forest (a)": "random_forest_a", "random_forest (b)": "random_forest_b",
           "lightgbm (a)": "lightgbm_a", "lightgbm (b)": "lightgbm_b",
           "tabpfn (a)": "tabpfn_a", "tabpfn (b)": "tabpfn_b",
           "tabicl (a)": "tabicl_a", "tabicl (b)": "tabicl_b"}
DETALLE_E8 = {"random_forest (a)": "random_forest_hiperparametros_detalle.csv",
              "random_forest (b)": "random_forest_b_hiperparametros_detalle.csv",
              "lightgbm (a)": "lightgbm_hiperparametros_detalle.csv",
              "lightgbm (b)": "lightgbm_b_hiperparametros_detalle.csv",
              "tabpfn (a)": "tabpfn_a_hiperparametros_detalle.csv",
              "tabpfn (b)": "tabpfn_b_hiperparametros_detalle.csv",
              "tabicl (a)": "tabicl_a_hiperparametros_detalle.csv",
              "tabicl (b)": "tabicl_b_hiperparametros_detalle.csv",
              "ridge (b)": "ridge_b_hiperparametros_detalle.csv"}


def forma(nombre):
    return "b" if nombre.endswith("(b)") else "a"


def estimador_y_prep(nombre):
    """(crear_estimador, escalar, preprocesar, semillas) del candidato, como en la etapa 8."""
    fam = nombre.split(" ")[0]
    if fam == "ridge":
        from sklearn.linear_model import Ridge
        return (lambda p, s: Ridge(alpha=p["alpha"])), True, None, [0]
    if fam == "random_forest":
        return _cargar("rf7", "07_random_forest.py").crear_estimador, False, None, c.SEMILLAS
    if fam == "lightgbm":
        return _cargar("lgb7", "07_lightgbm.py").crear_estimador, False, None, c.SEMILLAS
    if fam == "tabpfn":
        return _cargar("pfn8", "08_tabpfn.py").crear_estimador, False, c.preprocesador_crudo, c.SEMILLAS
    if fam == "tabicl":
        return _cargar("icl8", "08_tabicl.py").crear_estimador, False, c.preprocesador_crudo, c.SEMILLAS
    raise ValueError(nombre)


def referencia_por_area(d_ajuste, d_eval, f):
    """Diseño §6.1 (etapas 5 y 8): mediana del área en el ajuste (Q12 o Q12/rama); si el área
    tiene < 5 pozos de ajuste o no aparece, mediana de todo el ajuste. Usa TODOS los pozos del
    ajuste (la adenda 01 no cambia la referencia)."""
    v = d_ajuste["q12_m3"] if f == "a" else d_ajuste["q12_m3"] / d_ajuste["rama_m"]
    n = d_ajuste.groupby("area").size()
    med = v.groupby(d_ajuste["area"]).median()
    ok = set(n[n >= c.MIN_POZOS_RESPALDO].index)
    base = np.where(d_eval["area"].isin(ok), d_eval["area"].map(med).astype(float), float(v.median()))
    return base if f == "a" else base * d_eval["rama_m"].values


def predecir_pliegues(nombre, train):
    filas = []
    for pl, (anios_fit, anio_eval) in c.PLIEGUES.items():
        d_all = train[train["anio_primera_produccion"].isin(anios_fit)]
        d_eval = train[train["anio_primera_produccion"] == anio_eval]
        assert d_eval["anio_primera_produccion"].max() <= 2022
        if nombre.startswith("referencia"):
            preds = {0: referencia_por_area(d_all, d_eval, forma(nombre))}
        else:
            crear, escalar, prep, semillas = estimador_y_prep(nombre)
            d_fit = c.para_ajuste(d_all)                                   # adenda 01
            preds = {s: c.ajustar_y_predecir(crear, CONGELADOS[nombre], s, d_fit, d_eval,
                                             forma(nombre), escalar, prep)[1] for s in semillas}
        for s, p in preds.items():
            o = d_eval[["idpozo", "pad", "anio_primera_produccion", "rama_m", "operadora", "area",
                        "arranque_irregular"]].copy()
            o.insert(0, "semilla", s)
            o.insert(0, "anio_evaluado", anio_eval)
            o.insert(0, "pliegue", pl)
            o.insert(0, "modelo", nombre)
            o["prediccion_q12_m3"] = p
            o["observado_q12_m3"] = d_eval["q12_m3"].values
            filas.append(o)
    return pd.concat(filas, ignore_index=True)


def esperado_etapa8(nombre):
    """MAE por pliegue y semilla que la etapa 8 guardó para la configuración congelada."""
    if nombre == "ridge (a)":
        h = pd.read_csv(OUT_VAL / "ridge_hiperparametros.csv")
        h = h[h["alpha"] == 100.0].iloc[0]
        return {("A", 0): h["mae_pliegue_A_m3"], ("B", 0): h["mae_pliegue_B_m3"]}
    if nombre not in DETALLE_E8:
        return None
    d = pd.read_csv(OUT_VAL / DETALLE_E8[nombre])
    for k, v in CONGELADOS[nombre].items():
        d = d[np.isclose(d[k], v)]
    return {(r["pliegue"], int(r["semilla"])): r["mae_m3"] for _, r in d.iterrows()}


def controlar(nombre, pred):
    mae = pred.assign(e=(pred["prediccion_q12_m3"] - pred["observado_q12_m3"]).abs()) \
              .groupby(["pliegue", "semilla"])["e"].mean()
    esp = esperado_etapa8(nombre)
    filas = []
    for (pl, s), v in mae.items():
        e = esp.get((pl, s)) if esp else None
        filas.append({"modelo": nombre, "pliegue": pl, "semilla": s, "mae_m3": round(v, 3),
                      "mae_etapa8_m3": e, "diferencia_m3": (round(v - e, 3) if e is not None else None)})
    t = pd.DataFrame(filas)
    if nombre.startswith("ridge"):
        assert (t["diferencia_m3"].abs() < 0.01).all(), f"{nombre}: no reproduce la etapa 8\n{t}"
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelos", nargs="+", default=list(FAMILIAS), choices=list(FAMILIAS))
    args = ap.parse_args()
    t0 = time.time()
    train, val, sha = c.leer_datos()          # verifica SHA-256 y descarta la prueba
    del val                                   # la validación 2023 no se usa en esta etapa

    # Control de la referencia: con el ajuste 2016-2022 reproduce las etapas 5 y 8 en 2023.
    _, val_ctrl, _ = c.leer_datos()
    for f, arch in (("a", "referencia.csv"), ("b", "referencia_b.csv")):
        r = pd.read_csv(OUT_VAL / arch).set_index("idpozo").loc[val_ctrl["idpozo"], "prediccion_q12_m3"]
        assert np.allclose(referencia_por_area(train, val_ctrl, f), r.values, rtol=0, atol=1e-6), arch
    del val_ctrl
    print("[OK] La función de referencia reproduce referencia.csv y referencia_b.csv")

    controles = []
    for fam in args.modelos:
        for nombre in FAMILIAS[fam]:
            t1 = time.time()
            pred = predecir_pliegues(nombre, train)
            pred.to_csv(OUT / f"router_pliegues_{PREFIJO[nombre]}.csv", index=False)
            ctrl = controlar(nombre, pred)
            controles.append(ctrl)
            print(f"[OK] {nombre}: {len(pred)} filas ({time.time() - t1:.0f} s)")
            print(ctrl.to_string(index=False))
    ctrl = pd.concat(controles, ignore_index=True)
    sufijo = "_".join(args.modelos)
    ctrl.to_csv(OUT / f"router_pliegues_control_{sufijo}.csv", index=False)
    v = c.versiones()
    pd.Series({**{k: str(x) for k, x in v.items()}, "sha256_tabla": sha,
               "modelos": " ".join(args.modelos)}).to_csv(OUT / f"router_pliegues_versiones_{sufijo}.csv",
                                                          header=["valor"])
    print(f"[OK] Listo en {time.time() - t0:.0f} s. Versiones: {v}")


if __name__ == "__main__":
    sys.exit(main())
