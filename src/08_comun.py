"""
Etapa 8 — Funciones comunes para la forma (b) del objetivo y la selección
TFI Vaca Muerta — Lucila Moreno (código generado con IA, Claude; ver declaración en 08_seleccion.md)

No se ejecuta solo: lo cargan 08_referencia_ridge_b.py, 08_random_forest_b.py, 08_lightgbm_b.py
y 08_seleccion.py. Reutiliza sin cambios 07_comun.py (lectura con verificación y descarte de la
prueba, pipeline, métricas, bootstrap por PAD, subconjuntos, pozo típico) y le agrega la forma
del objetivo como parámetro.

Forma (a): el modelo aprende log(Q12)        -> Q12 = exp(predicción)
Forma (b): el modelo aprende log(Q12 / rama) -> Q12 = exp(predicción) × rama   (diseño §3.2)

Las entradas son las mismas en las dos formas (diseño §4.1): la rama sigue siendo una entrada.
"""
import importlib.util
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.pipeline import Pipeline

_spec = importlib.util.spec_from_file_location("comun7", Path(__file__).with_name("07_comun.py"))
c7 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(c7)

# Se reexportan los nombres de 07_comun.py que se usan en la etapa 8
OUT, ENTRADAS, NUMERICAS, CATEGORICAS = c7.OUT, c7.ENTRADAS, c7.NUMERICAS, c7.CATEGORICAS
PLIEGUES, SEMILLAS, UMBRAL_RAMA_LARGA = c7.PLIEGUES, c7.SEMILLAS, c7.UMBRAL_RAMA_LARGA
OPERADORA_YPF, REF, RIDGE = c7.OPERADORA_YPF, c7.REF, c7.RIDGE
leer_datos, para_ajuste, preprocesador, metricas = c7.leer_datos, c7.para_ajuste, c7.preprocesador, c7.metricas
Bootstrap, verificar_bootstrap_etapa6 = c7.Bootstrap, c7.verificar_bootstrap_etapa6
tabla_subconjuntos, pozo_tipico_con_ramas, RAMAS_CURVA = c7.tabla_subconjuntos, c7.pozo_tipico_con_ramas, c7.RAMAS_CURVA
versiones, plt, estilo = c7.versiones, c7.plt, c7.estilo
AZUL, NARANJA, VERDE, VIOLETA, TINTA, GRIS = c7.AZUL, c7.NARANJA, c7.VERDE, c7.VIOLETA, c7.TINTA, c7.GRIS

MIN_POZOS_RESPALDO = 5                           # diseño §6.1 (respaldo de la referencia)
ALPHAS_RIDGE = [0.1, 1.0, 10.0, 100.0, 1000.0]   # diseño §6.3

# Los candidatos en el orden de simplicidad del diseño §9 (del más simple al más complejo).
# Los cuatro últimos (TabPFN y TabICL) los agrega la adenda 03 (19/11/2026).
ORDEN = ["referencia_por_area (a)", "referencia_por_area (b)", "ridge (a)", "ridge (b)",
         "random_forest (a)", "random_forest (b)", "lightgbm (a)", "lightgbm (b)",
         "tabpfn (a)", "tabpfn (b)", "tabicl (a)", "tabicl (b)"]
ORDEN_ORIGINAL = ORDEN[:8]                       # los ocho del diseño congelado
ETIQ = {"referencia_por_area (a)": "Referencia (a)", "referencia_por_area (b)": "Referencia (b)",
        "ridge (a)": "Ridge (a)", "ridge (b)": "Ridge (b)",
        "random_forest (a)": "Random Forest (a)", "random_forest (b)": "Random Forest (b)",
        "lightgbm (a)": "LightGBM (a)", "lightgbm (b)": "LightGBM (b)",
        "tabpfn (a)": "TabPFN (a)", "tabpfn (b)": "TabPFN (b)",
        "tabicl (a)": "TabICL (a)", "tabicl (b)": "TabICL (b)"}
COLOR_MODELO = {"referencia_por_area": NARANJA, "ridge": AZUL, "random_forest": VERDE, "lightgbm": VIOLETA,
                "tabpfn": "#c4407a", "tabicl": "#7a6a2f"}


def color(nombre):
    return COLOR_MODELO[nombre.split(" ")[0]]


def es_b(nombre):
    return nombre.endswith("(b)")


# ---- Objetivo según la forma ---------------------------------------------------------
def objetivo(d, forma):
    q = d["q12_m3"].values
    return np.log(q) if forma == "a" else np.log(q / d["rama_m"].values)


def retransformar(pred_log, d, forma):
    q = np.exp(pred_log)
    return q if forma == "a" else q * d["rama_m"].values


def ajustar_y_predecir(crear_estimador, params, semilla, d_fit, d_pred, forma, escalar=False,
                       preprocesar=None):
    """Ajusta todo el pipeline SOLO con d_fit y devuelve Q12 en m³ para d_pred.
    `preprocesar` (opcional) crea el preprocesamiento; por defecto, el del diseño §6.2."""
    prep = preprocesar() if preprocesar else preprocesador(escalar)
    m = Pipeline([("prep", prep), ("modelo", crear_estimador(params, semilla))])
    m.fit(d_fit[ENTRADAS], objetivo(d_fit, forma))
    return m, retransformar(m.predict(d_pred[ENTRADAS]), d_pred, forma)


def predecir(m, d, forma):
    return retransformar(m.predict(d[ENTRADAS]), d, forma)


def elegir_hiperparametros(nombre, crear_estimador, grilla, train, forma, escalar=False,
                           semillas=SEMILLAS, log=print, preprocesar=None):
    """Diseño §6.3 y §6.4: 2 pliegues (2021 y 2022) × semillas; menor MAE promedio en m³."""
    filas = []
    for i_cfg, params in enumerate(grilla):
        for pliegue, (anios_fit, anio_eval) in PLIEGUES.items():
            d_fit = para_ajuste(train[train["anio_primera_produccion"].isin(anios_fit)])
            d_eval = train[train["anio_primera_produccion"] == anio_eval]
            for s in semillas:
                _, pred = ajustar_y_predecir(crear_estimador, params, s, d_fit, d_eval, forma, escalar,
                                             preprocesar)
                filas.append({"modelo": nombre, "configuracion": i_cfg, **params, "pliegue": pliegue,
                              "anio_evaluado": anio_eval, "semilla": s, "n_ajuste": len(d_fit),
                              "n_eval": len(d_eval),
                              "mae_m3": float(np.mean(np.abs(pred - d_eval["q12_m3"].values)))})
        log(f"  {nombre} config {i_cfg} {params}: listo")
    detalle = pd.DataFrame(filas)
    res = []
    for i_cfg, params in enumerate(grilla):
        ci = detalle[detalle["configuracion"] == i_cfg]
        res.append({"modelo": nombre, "configuracion": i_cfg, **params,
                    "mae_pliegue_A_m3": ci.loc[ci["pliegue"] == "A", "mae_m3"].mean(),
                    "mae_pliegue_B_m3": ci.loc[ci["pliegue"] == "B", "mae_m3"].mean(),
                    "mae_promedio_m3": ci["mae_m3"].mean(),
                    "desvio_entre_semillas_m3": (ci.groupby("semilla")["mae_m3"].mean().std(ddof=1)
                                                 if len(semillas) > 1 else 0.0)})
    resumen = pd.DataFrame(res)
    i_best = int(resumen.loc[resumen["mae_promedio_m3"].idxmin(), "configuracion"])
    resumen["elegido"] = resumen["configuracion"] == i_best
    return detalle, resumen, grilla[i_best]


# ---- Lectura de predicciones guardadas (matriz pozos × semillas) ---------------------
ARCHIVOS = {"referencia_por_area (a)": "referencia.csv", "referencia_por_area (b)": "referencia_b.csv",
            "ridge (a)": "ridge.csv", "ridge (b)": "ridge_b.csv",
            "random_forest (a)": "random_forest.csv", "random_forest (b)": "random_forest_b.csv",
            "lightgbm (a)": "lightgbm.csv", "lightgbm (b)": "lightgbm_b.csv",
            "tabpfn (a)": "tabpfn_a.csv", "tabpfn (b)": "tabpfn_b.csv",
            "tabicl (a)": "tabicl_a.csv", "tabicl (b)": "tabicl_b.csv"}


def leer_predicciones(nombre, val):
    """Devuelve la matriz pozos × semillas en el orden de `val`, o None si falta el archivo."""
    ruta = OUT / ARCHIVOS[nombre]
    if not ruta.exists():
        return None
    d = pd.read_csv(ruta)
    if "semilla" not in d.columns:
        d["semilla"] = 0
    ancho = d.pivot(index="idpozo", columns="semilla", values="prediccion_q12_m3").loc[val["idpozo"]]
    assert ancho.notna().all().all(), f"{ruta.name}: faltan pozos de validación"
    obs = d.groupby("idpozo")["observado_q12_m3"].first().loc[val["idpozo"]].values
    assert np.allclose(obs, val["q12_m3"].values), f"{ruta.name}: los observados no coinciden"
    if ancho.shape[1] > 1:
        assert list(ancho.columns) == SEMILLAS, f"{ruta.name}: no están las semillas 0 a 4"
    return ancho.values


def salida_predicciones(nombre, val, P):
    filas = []
    for k in range(P.shape[1]):
        o = val[["idpozo", "sigla", "anio_primera_produccion", "particion", "rama_m",
                 "operadora", "area"]].copy()
        if P.shape[1] > 1:
            o.insert(0, "semilla", SEMILLAS[k])
        o.insert(0, "modelo", nombre)
        o["prediccion_q12_m3"], o["observado_q12_m3"] = P[:, k], val["q12_m3"].values
        filas.append(o)
    out = pd.concat(filas)
    return out.sort_values((["semilla"] if P.shape[1] > 1 else []) + ["idpozo"])


# ---- Flujo completo de un árbol en forma (b) (lo llaman 08_random_forest_b.py y 08_lightgbm_b.py)
def correr_arbol_b(nombre, prefijo, nombre_a, crear_estimador, grilla, extra_versiones=None):
    """Igual que correr_modelo de la etapa 7, con la forma (b): hiperparámetros con 2 pliegues ×
    5 semillas, ajuste 2016-2022, validación 2023, bootstrap frente a la referencia (a) y a su
    propia forma (a) (P2), subconjuntos y curva de rama. Archivos con el prefijo «<modelo>_b»."""
    return correr_forma(nombre, prefijo, nombre_a, crear_estimador, grilla, "b", extra_versiones)


def correr_forma(nombre, prefijo, nombre_comparar, crear_estimador, grilla, forma,
                 extra_versiones=None, preprocesar=None, datos=None):
    """Flujo completo de un modelo con semillas en la forma indicada. `nombre_comparar` es la otra
    forma del mismo modelo (para P2), o None. `datos` permite pasar (train, val, sha) ya leídos."""
    t0 = time.time()
    train, val, sha = datos if datos is not None else leer_datos()
    y = val["q12_m3"].values

    detalle, cv, params = elegir_hiperparametros(
        nombre, crear_estimador, grilla, train, forma,
        log=lambda m: print(f"{m} ({time.time() - t0:.0f} s)"), preprocesar=preprocesar)
    detalle.round(3).to_csv(OUT / f"{prefijo}_hiperparametros_detalle.csv", index=False)
    cv.round(2).to_csv(OUT / f"{prefijo}_hiperparametros.csv", index=False)
    print(f"\n--- Hiperparámetros, forma ({forma}) (promedio de 2 pliegues × 5 semillas) ---")
    print(cv.round(1).to_string(index=False))
    print(f"[OK] Elegido: {params}")

    ajuste = para_ajuste(train)
    aj = ~train[c7.EXCLUIR_DEL_AJUSTE].values
    cols, filas_sem, filas_train, modelos = [], [], [], []
    for s in SEMILLAS:
        mod, p = ajustar_y_predecir(crear_estimador, params, s, ajuste, val, forma,
                                    preprocesar=preprocesar)
        modelos.append(mod); cols.append(p)
        filas_sem.append({"modelo": nombre, "semilla": s, **metricas(y, p)})
        p_tr = predecir(mod, train, forma)
        mt = metricas(train["q12_m3"].values[aj], p_tr[aj])
        filas_train.append({"modelo": nombre, "semilla": s, "entrenamiento_mae_m3": mt["mae_m3"],
                            "entrenamiento_r2": mt["r2"], "validacion_mae_m3": filas_sem[-1]["mae_m3"]})
    P = np.column_stack(cols)
    por_semilla = pd.DataFrame(filas_sem)
    por_semilla.round(4).to_csv(OUT / f"{prefijo}_validacion_por_semilla.csv", index=False)
    salida_predicciones(nombre, val, P).to_csv(OUT / f"{prefijo}.csv", index=False)
    sobre = pd.DataFrame(filas_train)
    sobre.round(3).to_csv(OUT / f"{prefijo}_entrenamiento_vs_validacion.csv", index=False)
    print(f"[OK] Ajuste final con {len(ajuste)} pozos (sin {int((~aj).sum())} con arranque irregular)")

    prom = por_semilla.drop(columns=["modelo", "semilla"]).mean().to_dict()
    prom["n_pozos"] = int(prom["n_pozos"])
    prom["mae_desvio_semillas_m3"] = float(por_semilla["mae_m3"].std(ddof=1))
    print(f"\n--- Validación 2023, {nombre} (promedio de 5 semillas) ---")
    print(pd.Series(prom).round(3).to_string())

    # Bootstrap: frente a la referencia (a) y frente a su forma (a) (P2)
    bs = Bootstrap(val)
    verificar_bootstrap_etapa6(bs, val)
    Pref = val[["pred_referencia"]].values
    Pa = leer_predicciones(nombre_comparar, val) if nombre_comparar else None
    comp = [bs.comparar(nombre, P, REF, Pref)]
    if Pa is not None:
        comp.append(bs.comparar(nombre, P, nombre_comparar, Pa))
    boot = pd.DataFrame(comp)
    boot.round(2).to_csv(OUT / f"{prefijo}_bootstrap.csv", index=False)
    boot_sem = pd.DataFrame([{"modelo": nombre, "semilla": s,
                              **{k: v for k, v in bs.comparar(nombre, P[:, [i]], REF, Pref).items()
                                 if k in ("diferencia_mae_m3", "ic95_inf_m3", "ic95_sup_m3", "significativa")}}
                             for i, s in enumerate(SEMILLAS)])
    boot_sem.round(2).to_csv(OUT / f"{prefijo}_bootstrap_por_semilla.csv", index=False)
    print("\n--- Bootstrap por PAD (MAE promedio de 5 semillas; a − b) ---")
    print(boot.round(1).to_string(index=False))

    pred_sub = {REF: Pref, nombre: P}
    if Pa is not None:
        pred_sub[nombre_comparar] = Pa
    sub = tabla_subconjuntos(val, pred_sub)
    sub.round(4).to_csv(OUT / f"{prefijo}_validacion_subconjuntos.csv", index=False)
    print("\n--- Subconjuntos ---")
    print(sub[sub["subconjunto"].isin(["todos", f"rama > {UMBRAL_RAMA_LARGA} m", "YPF",
                                       "resto de operadoras"])].round(1).to_string(index=False))

    # Curva de rama del pozo típico (promedio de las 5 semillas)
    curva = pozo_tipico_con_ramas(train, RAMAS_CURVA)
    curva_out = pd.DataFrame({"rama_m": RAMAS_CURVA,
                              nombre: np.mean([predecir(m, curva, forma) for m in modelos], axis=0)})
    curva_out.round(1).to_csv(OUT / f"{prefijo}_curva_rama.csv", index=False)

    # Gráfico de hiperparámetros
    cc = cv.reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(5.6, 3.8))
    etq = [", ".join(f"{k}={v}" for k, v in grilla[i].items()) for i in cc["configuracion"]]
    ax.barh(range(len(cc)), cc["mae_promedio_m3"] / 1000, xerr=cc["desvio_entre_semillas_m3"] / 1000,
            color=[color(nombre) if e else "#c9c8c2" for e in cc["elegido"]],
            error_kw={"ecolor": TINTA, "lw": 0.8, "capsize": 2})
    ax.set_yticks(range(len(cc))); ax.set_yticklabels(etq, fontsize=8); ax.invert_yaxis()
    ax.set_xlim(cc["mae_promedio_m3"].min() / 1000 * 0.9, cc["mae_promedio_m3"].max() / 1000 * 1.04)
    ax.set_xlabel("MAE promedio, pliegues 2021 y 2022 (miles de m³)")
    ax.set_title(f"{ETIQ[nombre]}: 2 pliegues × 5 semillas\n(barra = desvío entre semillas; color = elegida)",
                 loc="left", fontsize=9.5, color=TINTA); estilo(ax)
    fig.tight_layout(); fig.savefig(OUT / f"08_{prefijo}_hiperparametros.png", dpi=160); plt.close(fig)

    v = versiones(extra_versiones)
    resumen = {"modelo": nombre, "forma": forma, "versiones": v, "sha256_tabla": sha,
               "entradas": {"numericas": NUMERICAS, "categoricas": CATEGORICAS},
               "grilla": grilla, "hiperparametros_elegidos": params,
               "metricas_validacion_promedio_5_semillas": prom,
               "bootstrap": boot.to_dict(orient="records"),
               "semillas_significativas_vs_referencia": int(boot_sem["significativa"].sum()),
               "sobreajuste": sobre[["entrenamiento_mae_m3", "validacion_mae_m3"]].mean().to_dict(),
               "segundos": round(time.time() - t0, 1)}
    with open(OUT / f"{prefijo}_resumen.json", "w", encoding="utf-8") as f:
        json.dump(resumen, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n[OK] Versiones: {v}")
    print(f"[OK] Listo en {time.time() - t0:.0f} s. Resultados en {OUT} (prefijo «{prefijo}»)")


# ---- Adenda 03: preprocesamiento de los modelos fundacionales (TabPFN y TabICL) -------------
def preprocesador_crudo():
    """Adenda 03, §3: agrupación «otras» (< 10 pozos) en las categóricas; numéricas sin imputar
    ni escalar (los modelos tratan los faltantes y normalizan internamente, solo con el contexto
    de entrenamiento); sin one-hot. Devuelve un DataFrame: numéricas y después categóricas."""
    from sklearn.compose import ColumnTransformer
    ct = ColumnTransformer([("num", "passthrough", NUMERICAS),
                            ("cat", c7.AgruparRaras(), CATEGORICAS)],
                           verbose_feature_names_out=False)
    return ct.set_output(transform="pandas")


def correr_fundacional(base, crear_estimador, extra_versiones=None):
    """Adenda 03: corre las formas (a) y (b) de un modelo fundacional sin hiperparámetros que
    elegir (grilla de una sola configuración, los pliegues solo se informan). Archivos con los
    prefijos «<base>_a» y «<base>_b»."""
    datos = leer_datos()
    for forma, otra in [("a", None), ("b", f"{base} (a)")]:
        print(f"\n================ {ETIQ[f'{base} ({forma})']} ================")
        correr_forma(f"{base} ({forma})", f"{base}_{forma}", otra, crear_estimador, [{}], forma,
                     extra_versiones, preprocesar=preprocesador_crudo, datos=datos)
