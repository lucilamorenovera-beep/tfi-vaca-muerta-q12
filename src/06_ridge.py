"""
Etapa 6 — Ridge y evaluación en validación 2023
TFI Vaca Muerta — Lucila Moreno (código generado con IA, Claude; ver declaración en 06_ridge.md)

Qué hace, en orden:
  0. Verifica la huella SHA-256 de la tabla y descarta las filas de prueba (2024-2025)
     apenas se lee el archivo: el resto del script nunca las ve.
  1. Arma el pipeline del diseño congelado (§6.2): agrupación «otras» (<10 pozos de
     entrenamiento), imputación por mediana, StandardScaler, one-hot y Ridge sobre log(Q12).
  1b. Adenda 01: los pozos con `arranque_irregular` no se usan para ajustar.
  2. Elige alpha con los pliegues A (2016-2020 -> 2021) y B (2016-2021 -> 2022), por
     menor MAE promedio en m3 (§6.3). 2023 no participa.
  3. Reentrena con 2016-2022 y predice validación 2023. Métricas del §7.
  4. Bootstrap por PAD (§8.3): MAE(Ridge) - MAE(referencia), 2000 réplicas, semilla 2026.
  5. Subconjuntos fijos del §7 (rama larga, YPF/resto, banderas).
  6. Revisión pendiente de la etapa 4: residuos en log y peso de los 10 pozos de
     producción más baja; sensibilidad de la elección de alpha (solo informativa).
  7. Coeficientes (interpretabilidad) y gráficos.

Uso:  python src/06_ridge.py      (desde la carpeta vm/, o con VM_BASE=<ruta a vm>)
"""

import hashlib
import json
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

BASE = Path(os.environ.get("VM_BASE", Path(__file__).resolve().parents[1]))
SRC = BASE / "datos/procesados/tabla_pozos.csv"
SHA_FILE = BASE / "datos/procesados/tabla_pozos.sha256"
REF_CSV = BASE / "resultados/validacion/referencia.csv"
OUT = BASE / "resultados/validacion"
OUT.mkdir(parents=True, exist_ok=True)

# ---- Parámetros fijados en el diseño congelado (etapa 3) -------------------
NUMERICAS = ["x_lon", "y_lat", "rama_m", "etapas", "arena_t", "agua_m3", "presion_psi",
             "etapas_por_1000m", "arena_t_m", "agua_m3_m", "anio_primera_produccion"]
CATEGORICAS = ["area", "operadora", "tipo_terminacion"]
ENTRADAS = NUMERICAS + CATEGORICAS          # selección por nombre (§9 de 04_tabla_pozos.md)
ALPHAS = [0.1, 1, 10, 100, 1000]            # §6.3
PLIEGUES = {"A": (range(2016, 2021), 2021), "B": (range(2016, 2022), 2022)}
MIN_POZOS_CATEGORIA = 10                    # §4.3
UMBRAL_RAMA_LARGA = 3143                    # §7
N_BOOT, SEMILLA_BOOT = 2000, 2026           # §8.3
OPERADORA_YPF = "YPF S.A."
# Adenda 01 al diseño congelado (13/11/2026, decisión de Lucila): los pozos con la bandera
# `arranque_irregular` (auditoría, >= 6 meses en cero) se excluyen SOLO del ajuste de los
# modelos (incluidos los pliegues internos). Siguen en la población y en toda evaluación.
EXCLUIR_DEL_AJUSTE = "arranque_irregular"


def para_ajuste(d):
    """Filas que se usan para ajustar (Adenda 01). La evaluación usa siempre todas."""
    return d[~d[EXCLUIR_DEL_AJUSTE]]

# ---- 0. Lectura con verificación y descarte de la prueba -------------------
esperado = SHA_FILE.read_text().split()[0]
obtenido = hashlib.sha256(SRC.read_bytes()).hexdigest()
assert esperado == obtenido, f"SHA-256 no coincide: {obtenido}"
print(f"[OK] SHA-256 verificado: {obtenido}")

df = pd.read_csv(SRC)
df = df[df["particion"].isin(["entrenamiento", "validacion"])].reset_index(drop=True)
assert df["anio_primera_produccion"].max() == 2023, "apareció un año de prueba"
train = df[df["particion"] == "entrenamiento"].copy()
val = df[df["particion"] == "validacion"].copy()
assert train["anio_primera_produccion"].between(2016, 2022).all()
assert (val["anio_primera_produccion"] == 2023).all()
print(f"[OK] Entrenamiento {len(train)} · validación {len(val)} · prueba descartada al leer")

# Ninguna columna de trazabilidad o bandera entra al modelo
PROHIBIDAS = {"idpozo", "sigla", "primer_mes", "particion", "pad", "pozos_en_pad", "q12_m3",
              "q12_por_m", "n_registros_fractura", "refractura_descartada",
              "meses_fractura_a_produccion", "mes_faltante_imputado", "mes_imputado",
              "meses_cero", "arranque_irregular", "frac_mas_24m_antes", "etapas_marcado",
              "arena_t_marcado", "agua_m3_marcado", "presion_psi_marcado"}
assert not PROHIBIDAS & set(ENTRADAS)


# ---- 1. Pipeline -------------------------------------------------------------
class AgruparRaras(BaseEstimator, TransformerMixin):
    """Diseño §4.3: categorías con < min_pozos en el entrenamiento del ajuste -> «otras».
    Categorías nuevas (no vistas al ajustar) -> «otras». No elimina filas."""

    def __init__(self, min_pozos=MIN_POZOS_CATEGORIA):
        self.min_pozos = min_pozos

    def fit(self, X, y=None):
        X = pd.DataFrame(X)
        self.columnas_ = list(X.columns)
        self.frecuentes_ = {c: set(X[c].value_counts()[lambda s: s >= self.min_pozos].index)
                            for c in X.columns}
        return self

    def transform(self, X):
        X = pd.DataFrame(X, columns=self.columnas_).copy()
        for c in self.columnas_:
            X[c] = X[c].where(X[c].isin(self.frecuentes_[c]), "otras")
        return X

    def get_feature_names_out(self, input_features=None):
        return np.array(self.columnas_)


def crear_pipeline(alpha):
    prep = ColumnTransformer([
        ("num", Pipeline([("imputar", SimpleImputer(strategy="median")),
                          ("escalar", StandardScaler())]), NUMERICAS),
        ("cat", Pipeline([("otras", AgruparRaras()),
                          ("onehot", OneHotEncoder(handle_unknown="ignore",
                                                   sparse_output=False))]), CATEGORICAS),
    ])
    return Pipeline([("prep", prep), ("ridge", Ridge(alpha=alpha))])


def ajustar_y_predecir(alpha, d_fit, d_pred):
    """Ajusta todo el pipeline SOLO con d_fit (objetivo log(Q12)) y devuelve Q12 en m3."""
    m = crear_pipeline(alpha).fit(d_fit[ENTRADAS], np.log(d_fit["q12_m3"]))
    return m, np.exp(m.predict(d_pred[ENTRADAS]))


def metricas(y, yhat):
    e = yhat - y
    return {"n_pozos": int(len(y)),
            "mae_m3": float(np.mean(np.abs(e))),
            "mediana_error_absoluto_m3": float(np.median(np.abs(e))),
            "mediana_error_relativo": float(np.median(np.abs(e) / y)),
            "sesgo_medio_m3": float(np.mean(e)),
            "r2": float(1 - np.sum(e ** 2) / np.sum((y - y.mean()) ** 2))}


# ---- 2. Elección de alpha con pliegues internos -----------------------------
filas_cv = []
for alpha in ALPHAS:
    fila = {"alpha": alpha}
    for nombre, (anios_fit, anio_eval) in PLIEGUES.items():
        d_fit = para_ajuste(train[train["anio_primera_produccion"].isin(anios_fit)])
        d_eval = train[train["anio_primera_produccion"] == anio_eval]
        _, pred = ajustar_y_predecir(alpha, d_fit, d_eval)
        fila[f"mae_pliegue_{nombre}_m3"] = float(np.mean(np.abs(pred - d_eval["q12_m3"])))
        fila[f"n_eval_{nombre}"] = len(d_eval)
    fila["mae_promedio_m3"] = (fila["mae_pliegue_A_m3"] + fila["mae_pliegue_B_m3"]) / 2
    filas_cv.append(fila)
cv = pd.DataFrame(filas_cv)
alpha_elegido = float(cv.loc[cv["mae_promedio_m3"].idxmin(), "alpha"])
cv["elegido"] = cv["alpha"] == alpha_elegido
cv.round(2).to_csv(OUT / "ridge_hiperparametros.csv", index=False)
print("\n--- Elección de alpha (pliegues 2021 y 2022) ---")
print(cv.round(1).to_string(index=False))
print(f"[OK] alpha elegido = {alpha_elegido}")

# ---- 3. Modelo final 2016-2022 y validación 2023 -----------------------------
modelo, pred_val = ajustar_y_predecir(alpha_elegido, para_ajuste(train), val)
print(f"[OK] Ajuste final con {len(para_ajuste(train))} pozos (se excluyen {int(train[EXCLUIR_DEL_AJUSTE].sum())} con arranque irregular)")
pred_train = np.exp(modelo.predict(train[ENTRADAS]))
val["prediccion_q12_m3"] = pred_val
val["observado_q12_m3"] = val["q12_m3"]

ref = pd.read_csv(REF_CSV)[["idpozo", "prediccion_q12_m3"]].rename(
    columns={"prediccion_q12_m3": "pred_referencia"})
val = val.merge(ref, on="idpozo", how="left", validate="one_to_one")
assert val["pred_referencia"].notna().all()

m_ridge = metricas(val["q12_m3"].values, val["prediccion_q12_m3"].values)
m_ref = metricas(val["q12_m3"].values, val["pred_referencia"].values)
_aj = ~train[EXCLUIR_DEL_AJUSTE].values
m_train = metricas(train["q12_m3"].values[_aj], pred_train[_aj])   # pozos usados en el ajuste
assert abs(m_ref["mae_m3"] - 10698.30) < 0.01, "la referencia no coincide con la etapa 5"

# ---- 4. Bootstrap por PAD -----------------------------------------------------
def bootstrap_pad(d, col_a, col_b, n=N_BOOT, semilla=SEMILLA_BOOT):
    """IC 95 % percentil de MAE(col_a) - MAE(col_b), remuestreando PAD enteros."""
    g = d.assign(ea=(d[col_a] - d["q12_m3"]).abs(), eb=(d[col_b] - d["q12_m3"]).abs()) \
         .groupby("pad").agg(sa=("ea", "sum"), sb=("eb", "sum"), n=("ea", "size"))
    rng = np.random.default_rng(semilla)
    idx = rng.integers(0, len(g), size=(n, len(g)))
    sa, sb, nn = g["sa"].values[idx].sum(1), g["sb"].values[idx].sum(1), g["n"].values[idx].sum(1)
    dif = sa / nn - sb / nn
    obs = (d[col_a] - d["q12_m3"]).abs().mean() - (d[col_b] - d["q12_m3"]).abs().mean()
    lo, hi = np.percentile(dif, [2.5, 97.5])
    return {"diferencia_mae_m3": float(obs), "ic95_inf_m3": float(lo), "ic95_sup_m3": float(hi),
            "significativa": bool(lo > 0 or hi < 0), "n_pad": int(len(g)), "replicas": n,
            "semilla": semilla}

boot = bootstrap_pad(val, "prediccion_q12_m3", "pred_referencia")
print(f"\n--- Bootstrap por PAD: MAE(Ridge) − MAE(referencia) ---\n{boot}")

# ---- 5. Tabla de validación y subconjuntos -----------------------------------
tabla = pd.DataFrame([
    {"modelo": "referencia_por_area (a)", "alpha": None, **m_ref},
    {"modelo": "ridge (a)", "alpha": alpha_elegido, **m_ridge},
])
tabla.round(4).to_csv(OUT / "ridge_validacion_metricas.csv", index=False)

subconjuntos = {
    "todos": np.ones(len(val), bool),
    f"rama > {UMBRAL_RAMA_LARGA} m": val["rama_m"] > UMBRAL_RAMA_LARGA,
    f"rama <= {UMBRAL_RAMA_LARGA} m": val["rama_m"] <= UMBRAL_RAMA_LARGA,
    "YPF": val["operadora"] == OPERADORA_YPF,
    "resto de operadoras": val["operadora"] != OPERADORA_YPF,
    "sin arranque_irregular": ~val["arranque_irregular"],
    "con arranque_irregular": val["arranque_irregular"],
    "sin mes_faltante_imputado": ~val["mes_faltante_imputado"],
    "con mes_faltante_imputado": val["mes_faltante_imputado"],
}
filas_sub = []
for nombre, mask in subconjuntos.items():
    s = val[np.asarray(mask)]
    for mod, col in [("referencia_por_area (a)", "pred_referencia"), ("ridge (a)", "prediccion_q12_m3")]:
        e = s[col] - s["q12_m3"]
        filas_sub.append({"subconjunto": nombre, "modelo": mod, "n_pozos": len(s),
                          "mae_m3": e.abs().mean(), "sesgo_medio_m3": e.mean(),
                          "mediana_error_relativo": (e.abs() / s["q12_m3"]).median()})
sub = pd.DataFrame(filas_sub)
sub.round(4).to_csv(OUT / "ridge_validacion_subconjuntos.csv", index=False)
print("\n--- Subconjuntos ---")
print(sub.round(1).to_string(index=False))

salida = val[["idpozo", "sigla", "anio_primera_produccion", "particion", "rama_m", "operadora",
              "area", "prediccion_q12_m3", "observado_q12_m3"]].copy()
salida.insert(0, "modelo", "ridge (a)")
salida.sort_values("idpozo").to_csv(OUT / "ridge.csv", index=False)

# ---- 6. Revisión pendiente: residuos en log y pozos de producción muy baja ---
res_log = np.log(train["q12_m3"]) - np.log(pred_train)
train["residuo_log"] = res_log
bajos = train.nsmallest(10, "q12_m3")
ss_log = np.sum((res_log - res_log.mean()) ** 2)
peso_bajos_log = float(np.sum(bajos["residuo_log"] ** 2) / np.sum(res_log ** 2))
err_m3 = pred_train - train["q12_m3"]
peso_bajos_m3_abs = float(err_m3.loc[bajos.index].abs().sum() / err_m3.abs().sum())

def sensibilidad(ajuste, etiqueta):
    """Repite la elección de alpha con otro conjunto de AJUSTE (`ajuste`: función que
    filtra filas). Informativa: no reemplaza la regla vigente."""
    filas = []
    for alpha in ALPHAS:
        maes = []
        for anios_fit, anio_eval in PLIEGUES.values():
            d_fit = ajuste(train[train["anio_primera_produccion"].isin(anios_fit)])
            d_eval = train[train["anio_primera_produccion"] == anio_eval]   # evaluación completa
            _, p = ajustar_y_predecir(alpha, d_fit, d_eval)
            maes.append(np.mean(np.abs(p - d_eval["q12_m3"])))
        filas.append({"variante": etiqueta, "alpha": alpha, "mae_promedio_pliegues_m3": float(np.mean(maes))})
    f = pd.DataFrame(filas)
    i = f["mae_promedio_pliegues_m3"].idxmin()
    a = float(f.loc[i, "alpha"])
    _, p_val = ajustar_y_predecir(a, ajuste(train), val)
    return f, {"variante": etiqueta, "pozos_excluidos_del_ajuste": int(len(train) - len(ajuste(train))),
               "alpha_elegido": a, "mae_pliegues_m3": float(f.loc[i, "mae_promedio_pliegues_m3"]),
               "mae_validacion_m3": float(np.mean(np.abs(p_val - val["q12_m3"])))}

ids_bajos = set(bajos["idpozo"])
variantes = [
    (para_ajuste, "vigente (Adenda 01: sin arranque_irregular en el ajuste)"),
    (lambda d: d, "diseño original (todos los pozos en el ajuste)"),
    (lambda d: d[~d["idpozo"].isin(ids_bajos)], "sin los 10 pozos de Q12 más bajo en el ajuste"),
]
sens_filas, sens_res = [], []
for fn, etq in variantes:
    f, r = sensibilidad(fn, etq)
    sens_filas.append(f); sens_res.append(r)
pd.concat(sens_filas).round(2).to_csv(OUT / "ridge_sensibilidad_pliegues.csv", index=False)
pd.DataFrame(sens_res).round(2).to_csv(OUT / "ridge_sensibilidad_resumen.csv", index=False)
print("\n--- Sensibilidad (informativa) ---")
print(pd.DataFrame(sens_res).round(1).to_string(index=False))

bajos[["idpozo", "sigla", "anio_primera_produccion", "operadora", "q12_m3", "meses_cero",
       "arranque_irregular", "residuo_log"]].assign(
    prediccion_q12_m3=pred_train[bajos.index.map(train.index.get_loc)]).round(3).to_csv(
    OUT / "ridge_pozos_bajos_entrenamiento.csv", index=False)

# ---- 7. Coeficientes ------------------------------------------------------------
nombres = modelo.named_steps["prep"].get_feature_names_out()
coef = pd.DataFrame({"variable": nombres, "coeficiente_log": modelo.named_steps["ridge"].coef_})
coef["efecto_pct"] = (np.exp(coef["coeficiente_log"]) - 1) * 100
coef["tipo"] = np.where(coef["variable"].str.startswith("num__"),
                        "numérica (por 1 desvío estándar)", "categoría (frente al promedio)")
coef = coef.reindex(coef["coeficiente_log"].abs().sort_values(ascending=False).index)
coef.round(4).to_csv(OUT / "ridge_coeficientes.csv", index=False)
print("\n--- Coeficientes más grandes ---")
print(coef.head(12).round(3).to_string(index=False))

categorias_otras = {c: sorted(set(train[c]) - modelo.named_steps["prep"].named_transformers_["cat"]
                              .named_steps["otras"].frecuentes_[c]) for c in CATEGORICAS}
val_en_otras = {c: int((~val[c].isin(modelo.named_steps["prep"].named_transformers_["cat"]
                                     .named_steps["otras"].frecuentes_[c])).sum()) for c in CATEGORICAS}

# ---- 8. Gráficos -------------------------------------------------------------------
AZUL, NARANJA, TINTA, GRIS = "#2a78d6", "#eb6834", "#2b2b2b", "#8a8a85"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": GRIS,
                     "axes.labelcolor": TINTA, "xtick.color": TINTA, "ytick.color": TINTA})
fig, axes = plt.subplots(1, 2, figsize=(9, 4.3), sharex=True, sharey=True)
lim = [val["q12_m3"].min() * 0.8, max(val["q12_m3"].max(), val[["prediccion_q12_m3", "pred_referencia"]].max().max()) * 1.05]
for ax, col, color, tit, m in [(axes[0], "pred_referencia", NARANJA, "Referencia por área", m_ref),
                               (axes[1], "prediccion_q12_m3", AZUL, f"Ridge (alpha = {alpha_elegido:g})", m_ridge)]:
    ax.plot(lim, lim, color=GRIS, lw=1, ls="--", zorder=1)
    ax.scatter(val["q12_m3"] / 1000, val[col] / 1000, s=16, color=color, alpha=0.75,
               edgecolor="white", linewidth=0.6, zorder=2)
    ax.set_title(f"{tit}\nMAE {m['mae_m3']/1000:.1f} mil m³ · sesgo {m['sesgo_medio_m3']/1000:+.1f} mil m³",
                 fontsize=9.5, color=TINTA, loc="left")
    ax.set_xlabel("Q12 observado (miles de m³)")
    ax.grid(color="#e6e5e0", lw=0.6); ax.set_axisbelow(True)
    for s in ["top", "right"]: ax.spines[s].set_visible(False)
axes[0].set_ylabel("Q12 predicho (miles de m³)")
for ax in axes: ax.set_xlim(lim[0]/1000, lim[1]/1000); ax.set_ylim(lim[0]/1000, lim[1]/1000)
fig.suptitle("Validación 2023 (232 pozos): predicho frente a observado; la diagonal es la predicción perfecta",
             fontsize=9.5, color=TINTA, x=0.01, ha="left")
fig.tight_layout(); fig.savefig(OUT / "06_predicho_vs_observado.png", dpi=160); plt.close(fig)

fig, ax = plt.subplots(figsize=(7, 4))
ax.axhline(0, color=GRIS, lw=1)
ax.scatter(np.log(pred_train), res_log, s=12, color=AZUL, alpha=0.6, edgecolor="white", linewidth=0.5)
ax.scatter(np.log(pred_train[bajos.index.map(train.index.get_loc)]), bajos["residuo_log"],
           s=30, facecolor="none", edgecolor=TINTA, linewidth=1.1, label="10 pozos de Q12 más bajo")
ax.set_xlabel("log(Q12) ajustado"); ax.set_ylabel("residuo en log (observado − ajustado)")
ax.set_title("Residuos de Ridge en el entrenamiento 2016–2022, escala log\n(se muestran los 755 pozos, incluidos los 8 excluidos del ajuste)", loc="left", fontsize=9.5, color=TINTA)
ax.legend(frameon=False, loc="lower right"); ax.grid(color="#e6e5e0", lw=0.6); ax.set_axisbelow(True)
for s in ["top", "right"]: ax.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig(OUT / "06_residuos_log_entrenamiento.png", dpi=160); plt.close(fig)

# ---- 9. Resumen ------------------------------------------------------------------
resumen = {
    "versiones": {"python_sklearn": sklearn.__version__, "pandas": pd.__version__, "numpy": np.__version__},
    "sha256_tabla": obtenido,
    "entradas": {"numericas": NUMERICAS, "categoricas": CATEGORICAS},
    "alpha_elegido": alpha_elegido,
    "metricas_validacion": {"ridge (a)": m_ridge, "referencia_por_area (a)": m_ref},
    "metricas_entrenamiento_ridge": m_train,
    "bootstrap_ridge_menos_referencia": boot,
    "categorias_en_otras_entrenamiento": categorias_otras,
    "pozos_validacion_en_otras": val_en_otras,
    "revision_log": {"peso_10_bajos_en_suma_residuos2_log": peso_bajos_log,
                     "peso_10_bajos_en_suma_error_abs_m3": peso_bajos_m3_abs,
                     "sensibilidad": sens_res},
}
with open(OUT / "ridge_resumen.json", "w", encoding="utf-8") as f:
    json.dump(resumen, f, ensure_ascii=False, indent=2)
print(f"\n[OK] Train MAE {m_train['mae_m3']:.1f} · Val MAE {m_ridge['mae_m3']:.1f} · ref {m_ref['mae_m3']:.1f}")
print(f"[OK] Peso de los 10 pozos bajos: {peso_bajos_log:.1%} de la suma de residuos² en log, "
      f"{peso_bajos_m3_abs:.1%} del error absoluto en m3")
print(f"[OK] Categorías en «otras»: {categorias_otras}\n[OK] Pozos de validación en «otras»: {val_en_otras}")
