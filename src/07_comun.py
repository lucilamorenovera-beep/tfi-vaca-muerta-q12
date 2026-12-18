"""
Etapa 7 — Funciones comunes a Random Forest y LightGBM
TFI Vaca Muerta — Lucila Moreno (código generado con IA, Claude; ver declaración en 07_arboles.md)

No se ejecuta solo: lo cargan 07_random_forest.py, 07_lightgbm.py y 07_comparacion.py.
Contiene la lectura con verificación (y descarte de la prueba), el pipeline del diseño
congelado (§6.2), la elección de hiperparámetros con 2 pliegues × 5 semillas (§6.3 y §6.4),
las métricas (§7), el bootstrap por PAD con semillas (§8.3) y el estilo de los gráficos.
"""

import hashlib
import os
import platform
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
RIDGE_CSV = BASE / "resultados/validacion/ridge.csv"
OUT = BASE / "resultados/validacion"
OUT.mkdir(parents=True, exist_ok=True)

# ---- Parámetros fijados en el diseño congelado (etapa 3, §6.2-§6.4, §7, §8.3) ----
NUMERICAS = ["x_lon", "y_lat", "rama_m", "etapas", "arena_t", "agua_m3", "presion_psi",
             "etapas_por_1000m", "arena_t_m", "agua_m3_m", "anio_primera_produccion"]
CATEGORICAS = ["area", "operadora", "tipo_terminacion"]
ENTRADAS = NUMERICAS + CATEGORICAS
PLIEGUES = {"A": (range(2016, 2021), 2021), "B": (range(2016, 2022), 2022)}
SEMILLAS = [0, 1, 2, 3, 4]                       # §6.4 (devolución del tutor, 17/11/2026)
MIN_POZOS_CATEGORIA = 10                         # §4.3
UMBRAL_RAMA_LARGA = 3143                         # §7
N_BOOT, SEMILLA_BOOT = 2000, 2026                # §8.3
OPERADORA_YPF = "YPF S.A."
ALPHA_RIDGE = 100.0                              # elegido en la etapa 6 (solo para la curva de rama)
EXCLUIR_DEL_AJUSTE = "arranque_irregular"        # Adenda 01
REF, RIDGE = "referencia_por_area (a)", "ridge (a)"

PROHIBIDAS = {"idpozo", "sigla", "primer_mes", "particion", "pad", "pozos_en_pad", "q12_m3",
              "q12_por_m", "n_registros_fractura", "refractura_descartada",
              "meses_fractura_a_produccion", "mes_faltante_imputado", "mes_imputado",
              "meses_cero", "arranque_irregular", "frac_mas_24m_antes", "etapas_marcado",
              "arena_t_marcado", "agua_m3_marcado", "presion_psi_marcado"}
assert not PROHIBIDAS & set(ENTRADAS)


def para_ajuste(d):
    """Filas que se usan para ajustar (Adenda 01). La evaluación usa siempre todas."""
    return d[~d[EXCLUIR_DEL_AJUSTE]]


# ---- Lectura con verificación y descarte de la prueba ------------------------
def leer_datos():
    """Devuelve (train, val, sha). Las filas de prueba (2024-2025) se descartan al leer.
    `val` trae además las predicciones de la referencia (etapa 5) y de Ridge (etapa 6)."""
    esperado = SHA_FILE.read_text().split()[0]
    obtenido = hashlib.sha256(SRC.read_bytes()).hexdigest()
    assert esperado == obtenido, f"SHA-256 no coincide: {obtenido}"
    print(f"[OK] SHA-256 verificado: {obtenido}")
    df = pd.read_csv(SRC)
    df = df[df["particion"].isin(["entrenamiento", "validacion"])].reset_index(drop=True)
    assert df["anio_primera_produccion"].max() == 2023, "apareció un año de prueba"
    train = df[df["particion"] == "entrenamiento"].copy()
    val = df[df["particion"] == "validacion"].copy().reset_index(drop=True)
    assert train["anio_primera_produccion"].between(2016, 2022).all()
    assert (val["anio_primera_produccion"] == 2023).all()
    ref = pd.read_csv(REF_CSV)[["idpozo", "prediccion_q12_m3"]].rename(
        columns={"prediccion_q12_m3": "pred_referencia"})
    rid = pd.read_csv(RIDGE_CSV)[["idpozo", "prediccion_q12_m3"]].rename(
        columns={"prediccion_q12_m3": "pred_ridge"})
    val = val.merge(ref, on="idpozo", how="left", validate="one_to_one") \
             .merge(rid, on="idpozo", how="left", validate="one_to_one")
    assert val[["pred_referencia", "pred_ridge"]].notna().all().all()
    y = val["q12_m3"].values
    assert abs(np.mean(np.abs(val["pred_referencia"] - y)) - 10698.30) < 0.01, "la referencia no coincide con la etapa 5"
    assert abs(np.mean(np.abs(val["pred_ridge"] - y)) - 11272.06) < 0.01, "Ridge no coincide con la etapa 6"
    print(f"[OK] Entrenamiento {len(train)} · validación {len(val)} · prueba descartada al leer")
    return train, val, obtenido


# ---- Pipeline -------------------------------------------------------------------
class AgruparRaras(BaseEstimator, TransformerMixin):
    """Diseño §4.3: categorías con < min_pozos en el entrenamiento del ajuste -> «otras».
    Categorías nuevas (no vistas al ajustar) -> «otras». No elimina filas.
    (Misma clase que en src/06_ridge.py.)"""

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


def preprocesador(escalar=False):
    """§6.2: imputación por mediana (+ StandardScaler solo para Ridge), «otras» y one-hot."""
    num = [("imputar", SimpleImputer(strategy="median"))]
    if escalar:
        num.append(("escalar", StandardScaler()))
    return ColumnTransformer([
        ("num", Pipeline(num), NUMERICAS),
        ("cat", Pipeline([("otras", AgruparRaras()),
                          ("onehot", OneHotEncoder(handle_unknown="ignore",
                                                   sparse_output=False))]), CATEGORICAS),
    ])


def ajustar_y_predecir(crear_estimador, params, semilla, d_fit, d_pred, escalar=False):
    """Ajusta todo el pipeline SOLO con d_fit (objetivo log(Q12)) y devuelve Q12 en m3."""
    m = Pipeline([("prep", preprocesador(escalar)), ("modelo", crear_estimador(params, semilla))])
    m.fit(d_fit[ENTRADAS], np.log(d_fit["q12_m3"]))
    return m, np.exp(m.predict(d_pred[ENTRADAS]))


def crear_ridge(params, semilla):
    return Ridge(alpha=params["alpha"])


def metricas(y, yhat):
    e = yhat - y
    return {"n_pozos": int(len(y)),
            "mae_m3": float(np.mean(np.abs(e))),
            "mediana_error_absoluto_m3": float(np.median(np.abs(e))),
            "mediana_error_relativo": float(np.median(np.abs(e) / y)),
            "sesgo_medio_m3": float(np.mean(e)),
            "r2": float(1 - np.sum(e ** 2) / np.sum((y - y.mean()) ** 2))}


# ---- Hiperparámetros: 2 pliegues × 5 semillas -----------------------------------
def elegir_hiperparametros(nombre, crear_estimador, grilla, train, log=print):
    """§6.3 y §6.4: devuelve (detalle, resumen, params_elegidos)."""
    filas = []
    for i_cfg, params in enumerate(grilla):
        for pliegue, (anios_fit, anio_eval) in PLIEGUES.items():
            d_fit = para_ajuste(train[train["anio_primera_produccion"].isin(anios_fit)])
            d_eval = train[train["anio_primera_produccion"] == anio_eval]
            for s in SEMILLAS:
                _, pred = ajustar_y_predecir(crear_estimador, params, s, d_fit, d_eval)
                filas.append({"modelo": nombre, "configuracion": i_cfg, **params,
                              "pliegue": pliegue, "anio_evaluado": anio_eval, "semilla": s,
                              "n_ajuste": len(d_fit), "n_eval": len(d_eval),
                              "mae_m3": float(np.mean(np.abs(pred - d_eval["q12_m3"])))})
        log(f"  {nombre} config {i_cfg} {params}: listo")
    detalle = pd.DataFrame(filas)
    res = []
    for i_cfg, params in enumerate(grilla):
        ci = detalle[detalle["configuracion"] == i_cfg]
        res.append({"modelo": nombre, "configuracion": i_cfg, **params,
                    "mae_pliegue_A_m3": ci.loc[ci["pliegue"] == "A", "mae_m3"].mean(),
                    "mae_pliegue_B_m3": ci.loc[ci["pliegue"] == "B", "mae_m3"].mean(),
                    "mae_promedio_10_m3": ci["mae_m3"].mean(),
                    "desvio_entre_semillas_m3": ci.groupby("semilla")["mae_m3"].mean().std(ddof=1)})
    resumen = pd.DataFrame(res)
    i_best = int(resumen.loc[resumen["mae_promedio_10_m3"].idxmin(), "configuracion"])
    resumen["elegido"] = resumen["configuracion"] == i_best
    return detalle, resumen, grilla[i_best]


# ---- Bootstrap por PAD con semillas -----------------------------------------------
class Bootstrap:
    """§8.3 con cinco semillas: los mismos PAD sorteados (default_rng(2026)) para todos los
    modelos y todas las semillas; en cada réplica se promedian los MAE de las semillas."""

    def __init__(self, val):
        self.y = val["q12_m3"].values
        self.pad_ids, self.pad_idx = np.unique(val["pad"].values, return_inverse=True)
        n_pad = np.bincount(self.pad_idx)
        rng = np.random.default_rng(SEMILLA_BOOT)
        self.sorteo = rng.integers(0, len(self.pad_ids), size=(N_BOOT, len(self.pad_ids)))
        self.n_rep = n_pad[self.sorteo].sum(1)

    def _mae_replicas(self, P):
        E = np.abs(P - self.y[:, None])
        S = np.stack([np.bincount(self.pad_idx, weights=E[:, k], minlength=len(self.pad_ids))
                      for k in range(E.shape[1])], axis=1)
        return (S[self.sorteo].sum(1) / self.n_rep[:, None]).mean(1)

    def comparar(self, a, Pa, b, Pb):
        """IC 95 % percentil de MAE(a) − MAE(b). Pa, Pb: matrices pozos × semillas."""
        dif = self._mae_replicas(Pa) - self._mae_replicas(Pb)
        obs = np.abs(Pa - self.y[:, None]).mean(0).mean() - np.abs(Pb - self.y[:, None]).mean(0).mean()
        lo, hi = np.percentile(dif, [2.5, 97.5])
        return {"modelo_a": a, "modelo_b": b, "diferencia_mae_m3": float(obs),
                "ic95_inf_m3": float(lo), "ic95_sup_m3": float(hi),
                "significativa": bool(lo > 0 or hi < 0),
                "proporcion_replicas_a_mejor": float(np.mean(dif < 0)),
                "n_pad": int(len(self.pad_ids)), "replicas": N_BOOT, "semilla": SEMILLA_BOOT}


def verificar_bootstrap_etapa6(bs, val):
    r = bs.comparar(RIDGE, val[["pred_ridge"]].values, REF, val[["pred_referencia"]].values)
    assert abs(r["ic95_inf_m3"] + 1501.3) < 1 and abs(r["ic95_sup_m3"] - 2640.1) < 1, \
        "el bootstrap no reproduce el de la etapa 6"
    return r


def subconjuntos(val):
    """Subconjuntos fijos del §7 (máscaras booleanas)."""
    return {
        "todos": np.ones(len(val), bool),
        f"rama > {UMBRAL_RAMA_LARGA} m": (val["rama_m"] > UMBRAL_RAMA_LARGA).values,
        f"rama <= {UMBRAL_RAMA_LARGA} m": (val["rama_m"] <= UMBRAL_RAMA_LARGA).values,
        "YPF": (val["operadora"] == OPERADORA_YPF).values,
        "resto de operadoras": (val["operadora"] != OPERADORA_YPF).values,
        "sin arranque_irregular": (~val["arranque_irregular"]).values,
        "con arranque_irregular": val["arranque_irregular"].values,
        "sin mes_faltante_imputado": (~val["mes_faltante_imputado"]).values,
        "con mes_faltante_imputado": val["mes_faltante_imputado"].values,
    }


def tabla_subconjuntos(val, PRED):
    y = val["q12_m3"].values
    filas = []
    for nombre_sub, mask in subconjuntos(val).items():
        for mod, P in PRED.items():
            E = P[mask] - y[mask, None]
            maes = np.abs(E).mean(0)
            filas.append({"subconjunto": nombre_sub, "modelo": mod, "n_pozos": int(mask.sum()),
                          "mae_m3": float(maes.mean()),
                          "mae_desvio_semillas_m3": float(maes.std(ddof=1)) if P.shape[1] > 1 else 0.0,
                          "sesgo_medio_m3": float(E.mean(0).mean()),
                          "mediana_error_relativo": float(np.mean(np.median(np.abs(E) / y[mask, None], 0)))})
    return pd.DataFrame(filas)


# ---- Curva de extrapolación en rama --------------------------------------------------
def pozo_tipico_con_ramas(train, ramas):
    """Pozo típico del ENTRENAMIENTO (medianas numéricas, modas categóricas, año 2022) con la
    rama variando; arena, agua y etapas se recalculan con las intensidades por metro fijas."""
    tipico = {c: train[c].median() for c in NUMERICAS}
    tipico.update({c: train[c].mode().iat[0] for c in CATEGORICAS})
    tipico["anio_primera_produccion"] = 2022
    curva = pd.DataFrame([tipico] * len(ramas))
    curva["rama_m"] = ramas
    curva["arena_t"] = curva["arena_t_m"] * ramas
    curva["agua_m3"] = curva["agua_m3_m"] * ramas
    curva["etapas"] = np.round(curva["etapas_por_1000m"] * ramas / 1000)
    return curva


RAMAS_CURVA = np.arange(1000, 5001, 50)


def versiones(extra=None):
    v = {"python": platform.python_version(), "plataforma": platform.platform(),
         "scikit-learn": sklearn.__version__, "pandas": pd.__version__, "numpy": np.__version__,
         "colab": bool(os.environ.get("COLAB_RELEASE_TAG"))}
    v.update(extra or {})
    return v


# ---- Estilo de gráficos ----------------------------------------------------------------
AZUL, NARANJA, VERDE, VIOLETA, TINTA, GRIS = "#2a78d6", "#eb6834", "#2e9e6a", "#8a55c9", "#2b2b2b", "#8a8a85"
COLORES = {REF: NARANJA, RIDGE: AZUL, "random_forest (a)": VERDE, "lightgbm (a)": VIOLETA}
ETIQ = {REF: "Referencia por área", RIDGE: "Ridge (a)",
        "random_forest (a)": "Random Forest (a)", "lightgbm (a)": "LightGBM (a)"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": GRIS,
                     "axes.labelcolor": TINTA, "xtick.color": TINTA, "ytick.color": TINTA})


def estilo(ax):
    ax.grid(color="#e6e5e0", lw=0.6); ax.set_axisbelow(True)
    for s in ["top", "right"]: ax.spines[s].set_visible(False)


def grafico_curva_rama(curva_out, modelos, rama_max_train, ruta, titulo_extra=""):
    fig, ax = plt.subplots(figsize=(7.4, 4.2))
    ramas = curva_out["rama_m"].values
    ax.axvspan(rama_max_train, ramas.max(), color="#f1f0eb", zorder=0)
    for mod in modelos:
        ax.plot(ramas, curva_out[mod] / 1000, color=COLORES[mod], lw=1.8, label=ETIQ[mod])
    ax.axvline(rama_max_train, color=GRIS, lw=1, ls="--")
    ax.axvline(UMBRAL_RAMA_LARGA, color=GRIS, lw=0.8, ls=":")
    ymax = ax.get_ylim()[1]
    ax.text(rama_max_train - 50, ymax * 0.97, f"rama más larga de\nentrenamiento: {rama_max_train:.0f} m",
            fontsize=8, color=TINTA, va="top", ha="right")
    ax.text(UMBRAL_RAMA_LARGA - 50, ymax * 0.80, f"P95 = {UMBRAL_RAMA_LARGA} m", fontsize=8,
            color=TINTA, va="top", ha="right")
    ax.set_xlabel("Longitud de rama (m)"); ax.set_ylabel("Q12 predicho (miles de m³)")
    ax.set_title("Pozo típico del entrenamiento (2022) con la rama variando e intensidades por metro fijas"
                 + titulo_extra, loc="left", fontsize=9.5, color=TINTA)
    ax.legend(frameon=False, loc="lower right"); estilo(ax)
    fig.tight_layout(); fig.savefig(ruta, dpi=160); plt.close(fig)


# ---- Flujo completo de un modelo (lo llaman 07_random_forest.py y 07_lightgbm.py) ----
def correr_modelo(nombre, prefijo, crear_estimador, grilla, extra_versiones=None):
    """Hiperparámetros (2 pliegues × 5 semillas), ajuste 2016-2022 con 5 semillas, validación
    2023, bootstrap frente a referencia y Ridge, subconjuntos, sobreajuste, curva de rama y
    gráficos. Todos los archivos llevan el prefijo del modelo."""
    import json
    import time
    t0 = time.time()
    train, val, sha = leer_datos()
    y = val["q12_m3"].values

    # 1. Hiperparámetros
    detalle, cv, params = elegir_hiperparametros(
        nombre, crear_estimador, grilla, train,
        log=lambda m: print(f"{m} ({time.time() - t0:.0f} s)"))
    detalle.round(3).to_csv(OUT / f"{prefijo}_hiperparametros_detalle.csv", index=False)
    cv.round(2).to_csv(OUT / f"{prefijo}_hiperparametros.csv", index=False)
    print("\n--- Hiperparámetros (promedio de 2 pliegues × 5 semillas) ---")
    print(cv.round(1).to_string(index=False))
    print(f"[OK] Elegido: {params}")

    # 2. Ajuste 2016-2022 y validación 2023, cinco semillas
    ajuste = para_ajuste(train)
    aj = ~train[EXCLUIR_DEL_AJUSTE].values
    cols, filas_sem, filas_train, salidas, modelos = [], [], [], [], []
    for s in SEMILLAS:
        mod, p = ajustar_y_predecir(crear_estimador, params, s, ajuste, val)
        modelos.append(mod); cols.append(p)
        filas_sem.append({"modelo": nombre, "semilla": s, **metricas(y, p)})
        p_tr = np.exp(mod.predict(train[ENTRADAS]))
        filas_train.append({"modelo": nombre, "semilla": s,
                            "entrenamiento_mae_m3": metricas(train["q12_m3"].values[aj], p_tr[aj])["mae_m3"],
                            "entrenamiento_r2": metricas(train["q12_m3"].values[aj], p_tr[aj])["r2"],
                            "validacion_mae_m3": filas_sem[-1]["mae_m3"]})
        o = val[["idpozo", "sigla", "anio_primera_produccion", "particion", "rama_m",
                 "operadora", "area"]].copy()
        o.insert(0, "semilla", s); o.insert(0, "modelo", nombre)
        o["prediccion_q12_m3"], o["observado_q12_m3"] = p, y
        salidas.append(o)
    P = np.column_stack(cols)
    por_semilla = pd.DataFrame(filas_sem)
    por_semilla.round(4).to_csv(OUT / f"{prefijo}_validacion_por_semilla.csv", index=False)
    pd.concat(salidas).sort_values(["semilla", "idpozo"]).to_csv(OUT / f"{prefijo}.csv", index=False)
    sobre = pd.DataFrame(filas_train)
    sobre.round(3).to_csv(OUT / f"{prefijo}_entrenamiento_vs_validacion.csv", index=False)
    print(f"[OK] Ajuste final con {len(ajuste)} pozos (sin {int((~aj).sum())} con arranque irregular)")

    # 3. Métricas: promedio de las cinco semillas, junto a la referencia y Ridge
    prom = por_semilla.drop(columns=["modelo", "semilla"]).mean().to_dict()
    prom["n_pozos"] = int(prom["n_pozos"])
    tabla = pd.DataFrame([
        {"modelo": REF, "hiperparametros": "", "semillas": "—",
         **metricas(y, val["pred_referencia"].values), "mae_desvio_semillas_m3": 0.0},
        {"modelo": RIDGE, "hiperparametros": f"alpha={ALPHA_RIDGE:g}", "semillas": "—",
         **metricas(y, val["pred_ridge"].values), "mae_desvio_semillas_m3": 0.0},
        {"modelo": nombre, "hiperparametros": ", ".join(f"{k}={v}" for k, v in params.items()),
         "semillas": "0–4 (promedio)", **prom,
         "mae_desvio_semillas_m3": float(por_semilla["mae_m3"].std(ddof=1))}])
    tabla.round(4).to_csv(OUT / f"{prefijo}_validacion_metricas.csv", index=False)
    print("\n--- Validación 2023 ---")
    print(tabla.round(3).to_string(index=False))

    # 4. Bootstrap por PAD
    bs = Bootstrap(val)
    verificar_bootstrap_etapa6(bs, val)
    Pref, Prid = val[["pred_referencia"]].values, val[["pred_ridge"]].values
    boot = pd.DataFrame([bs.comparar(nombre, P, REF, Pref), bs.comparar(nombre, P, RIDGE, Prid)])
    boot.round(2).to_csv(OUT / f"{prefijo}_bootstrap.csv", index=False)
    boot_sem = pd.DataFrame([{"modelo": nombre, "semilla": s,
                              **{k: v for k, v in bs.comparar(nombre, P[:, [i]], REF, Pref).items()
                                 if k in ("diferencia_mae_m3", "ic95_inf_m3", "ic95_sup_m3", "significativa")}}
                             for i, s in enumerate(SEMILLAS)])
    boot_sem.round(2).to_csv(OUT / f"{prefijo}_bootstrap_por_semilla.csv", index=False)
    print("\n--- Bootstrap por PAD (MAE promedio de 5 semillas; a − b) ---")
    print(boot.round(1).to_string(index=False))

    # 5. Subconjuntos
    sub = tabla_subconjuntos(val, {REF: Pref, RIDGE: Prid, nombre: P})
    sub.round(4).to_csv(OUT / f"{prefijo}_validacion_subconjuntos.csv", index=False)
    print("\n--- Subconjuntos ---")
    print(sub.round(1).to_string(index=False))

    # 6. Curva de rama
    curva = pozo_tipico_con_ramas(train, RAMAS_CURVA)
    m_rid, _ = ajustar_y_predecir(crear_ridge, {"alpha": ALPHA_RIDGE}, 0, ajuste, val.head(1), escalar=True)
    curva_out = pd.DataFrame({"rama_m": RAMAS_CURVA, RIDGE: np.exp(m_rid.predict(curva[ENTRADAS])),
                              nombre: np.mean([np.exp(m.predict(curva[ENTRADAS])) for m in modelos], axis=0)})
    curva_out.round(1).to_csv(OUT / f"{prefijo}_curva_rama.csv", index=False)
    rama_max = float(train["rama_m"].max())

    # 7. Gráficos
    c = cv.reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(5.6, 3.8))
    etq = [", ".join(f"{k}={v}" for k, v in grilla[i].items()) for i in c["configuracion"]]
    ax.barh(range(len(c)), c["mae_promedio_10_m3"] / 1000, xerr=c["desvio_entre_semillas_m3"] / 1000,
            color=[COLORES[nombre] if e else "#c9c8c2" for e in c["elegido"]],
            error_kw={"ecolor": TINTA, "lw": 0.8, "capsize": 2})
    ax.set_yticks(range(len(c))); ax.set_yticklabels(etq, fontsize=8); ax.invert_yaxis()
    ax.set_xlim(c["mae_promedio_10_m3"].min() / 1000 * 0.9, c["mae_promedio_10_m3"].max() / 1000 * 1.04)
    ax.set_xlabel("MAE promedio, pliegues 2021 y 2022 (miles de m³)")
    ax.set_title(f"{ETIQ[nombre]}: 2 pliegues × 5 semillas\n(barra = desvío entre semillas; color = elegida)",
                 loc="left", fontsize=9.5, color=TINTA); estilo(ax)
    fig.tight_layout(); fig.savefig(OUT / f"07_{prefijo}_hiperparametros.png", dpi=160); plt.close(fig)

    fig, ax = plt.subplots(figsize=(4.8, 4.4))
    lim = [y.min() * 0.8 / 1000, max(y.max(), P.max()) * 1.05 / 1000]
    ax.plot(lim, lim, color=GRIS, lw=1, ls="--", zorder=1)
    ax.scatter(y / 1000, P[:, 0] / 1000, s=16, color=COLORES[nombre], alpha=0.75,
               edgecolor="white", linewidth=0.6, zorder=2)
    ax.set_title(f"{ETIQ[nombre]}, validación 2023 (semilla 0)\nMAE prom. 5 semillas {prom['mae_m3']/1000:.1f} mil m³ · "
                 f"sesgo {prom['sesgo_medio_m3']/1000:+.1f} mil m³", loc="left", fontsize=9.5, color=TINTA)
    ax.set_xlabel("Q12 observado (miles de m³)"); ax.set_ylabel("Q12 predicho (miles de m³)")
    ax.set_xlim(lim); ax.set_ylim(lim); estilo(ax)
    fig.tight_layout(); fig.savefig(OUT / f"07_{prefijo}_predicho_vs_observado.png", dpi=160); plt.close(fig)

    grafico_curva_rama(curva_out, [RIDGE, nombre], rama_max, OUT / f"07_{prefijo}_curva_rama.png")

    # 8. Resumen
    v = versiones(extra_versiones)
    resumen = {"modelo": nombre, "versiones": v, "sha256_tabla": sha,
               "entradas": {"numericas": NUMERICAS, "categoricas": CATEGORICAS},
               "grilla": grilla, "hiperparametros_elegidos": params,
               "metricas_validacion": tabla.set_index("modelo").to_dict(orient="index"),
               "bootstrap": boot.to_dict(orient="records"),
               "semillas_significativas_vs_referencia": int(boot_sem["significativa"].sum()),
               "sobreajuste": sobre[["entrenamiento_mae_m3", "validacion_mae_m3"]].mean().to_dict(),
               "rama_max_entrenamiento_m": rama_max, "segundos": round(time.time() - t0, 1)}
    with open(OUT / f"{prefijo}_resumen.json", "w", encoding="utf-8") as f:
        json.dump(resumen, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n[OK] Versiones: {v}")
    print(f"[OK] Listo en {time.time() - t0:.0f} s. Resultados en {OUT} (prefijo «{prefijo}»)")
