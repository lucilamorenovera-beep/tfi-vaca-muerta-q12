"""
Etapa 9 — Prueba 2024–2025, una sola vez
TFI Vaca Muerta — Lucila Moreno (código generado con IA, Claude; ver declaración en 09_prueba.md)

No elige nada: lee la configuración fijada en la etapa 8 (config/08_modelo_final.json, con su
huella SHA-256) y aplica el §10 del diseño congelado:

  1. reentrena los doce candidatos con 2016–2023 (entrenamiento + validación), con los
     hiperparámetros fijados; los modelos con aleatoriedad, con las semillas 0 a 4; la referencia
     por área se recalcula con 2016–2023 (respaldo si el área tiene < 5 pozos);
  2. predice los pozos 2024–2025 una sola vez y calcula las métricas del §7, en total y por año;
  3. resultado principal (P1): MAE(candidato) − MAE(referencia (a)) para cada candidato, con el
     intervalo bootstrap por PAD (2000 réplicas, default_rng(2026)); el modelo principal es la
     referencia (a) y el secundario TabPFN (a) (decisión con el tutor del 19/11/2026);
  4. P2: formas (a) y (b) en los pozos con rama > 3143 m;
  5. los demás candidatos son descriptivos: no cambian la elección.

Tres modos (uno por corrida):

  --ensayo        Entrena con 2016–2022 y evalúa en 2023 con el MISMO código que la prueba, y
                  comprueba que se reproducen los MAE de validación de la etapa 8. Las filas de
                  prueba se descartan al leer. Es el control de que el código está bien antes de
                  abrir la prueba.
  --simulacro     Recorre el flujo completo de la prueba (2016–2023 → 2024–2025) con valores de
                  Q12 INVENTADOS para los pozos de prueba (sorteados del entrenamiento). Sirve
                  para probar el código de métricas, bootstrap y gráficos sin mirar la prueba.
                  Las columnas de Q12 de prueba se borran al leer. Salidas en
                  resultados/prueba_simulacro/.
  --abrir-prueba  La prueba real. Exige los doce modelos y un ensayo aprobado con la misma
                  configuración en el mismo entorno. Predice primero los 619 pozos sin leer su
                  Q12; recién después lee los observados y deja el sello
                  resultados/prueba/09_apertura.json. Si el sello ya existe, se niega a correr
                  salvo con --reejecucion "motivo" (diseño §10, paso 6: se registra).

Uso (desde vm/):
  python src/09_prueba.py --ensayo [--modelos ref_a,ridge_a,...]
  python src/09_prueba.py --simulacro [--modelos ...]
  python src/09_prueba.py --abrir-prueba [--reejecucion "motivo"]

TabPFN, TabICL y LightGBM se corren en Google Colab (notebook 09_prueba_colab.ipynb), con las
mismas versiones que en la etapa 8.
"""
import argparse
import hashlib
import importlib.util
import json
import shutil
import sys
import time
from datetime import datetime
from importlib.metadata import version as _version, PackageNotFoundError
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge

_spec = importlib.util.spec_from_file_location("comun8", Path(__file__).with_name("08_comun.py"))
c = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(c)
c7 = c.c7
plt = c.plt
BASE = c7.BASE
TABLA, TABLA_SHA = c7.SRC, c7.SHA_FILE
CONFIG = BASE / "config/08_modelo_final.json"
CONFIG_SHA = BASE / "config/08_modelo_final.sha256"
VAL_ETAPA8 = BASE / "resultados/validacion/08_validacion_candidatos.csv"
FIG_DEF = BASE / "informe/figuras"
SALIDA = {"ensayo": BASE / "resultados/prueba_ensayo",
          "simulacro": BASE / "resultados/prueba_simulacro",
          "prueba": BASE / "resultados/prueba"}

REF = "referencia_por_area (a)"
CORTOS = {"ref_a": "referencia_por_area (a)", "ref_b": "referencia_por_area (b)",
          "ridge_a": "ridge (a)", "ridge_b": "ridge (b)",
          "rf_a": "random_forest (a)", "rf_b": "random_forest (b)",
          "lgbm_a": "lightgbm (a)", "lgbm_b": "lightgbm (b)",
          "tabpfn_a": "tabpfn (a)", "tabpfn_b": "tabpfn (b)",
          "tabicl_a": "tabicl (a)", "tabicl_b": "tabicl (b)"}
CON_SEMILLAS = {"random_forest", "lightgbm", "tabpfn", "tabicl"}
DETERMINISTAS = {"referencia_por_area", "ridge"}
# Versiones con las que se corrieron los candidatos en la etapa 8 (08_seleccion_resumen.json)
VERSIONES_ETAPA8 = {"lightgbm": "4.6.0", "tabpfn": "10.2.0", "tabicl": "2.2.0", "scikit-learn": "1.6.1"}
# Tolerancia del ensayo: deterministas (exacto); con semillas en el mismo entorno de la etapa 8
TOL_DETERMINISTA_M3 = 0.01
TOL_RELATIVA_SEMILLAS = 0.01
RNG_SIMULACRO = 20261120


def log(msg=""):
    print(msg, flush=True)


def sha256(ruta):
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


def version_o_nada(paquete):
    try:
        return _version(paquete)
    except PackageNotFoundError:
        return None


# ---- 1. Configuración y tabla verificadas --------------------------------------------
def leer_config():
    esperado = CONFIG_SHA.read_text().split()[0]
    obtenido = sha256(CONFIG)
    assert esperado == obtenido, f"la configuración cambió: SHA-256 {obtenido} ≠ {esperado}"
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    assert cfg["definitiva"], "la configuración de la etapa 8 no es definitiva"
    pr = cfg["prueba_etapa_9"]
    assert pr["modelo_principal"] == REF and pr["modelo_secundario"] == "tabpfn (a)"
    assert set(cfg["candidatos_para_informar_en_prueba"]) == set(c.ORDEN)
    log(f"[OK] Configuración verificada: SHA-256 {obtenido[:12]}… · principal {pr['modelo_principal']}"
        f" · secundario {pr['modelo_secundario']}")
    return cfg, obtenido


def leer_tabla(cfg, modo):
    """Devuelve (ajuste, evaluar) SIN el Q12 de los pozos de prueba (ni en ensayo ni en prueba)."""
    obtenido = sha256(TABLA)
    assert obtenido == TABLA_SHA.read_text().split()[0] == cfg["sha256_tabla"], "la tabla cambió"
    df = pd.read_csv(TABLA)
    es_prueba = df["particion"] == "prueba"
    # Las columnas derivadas de la producción de 2024–2025 se borran ANTES de cualquier cálculo.
    df.loc[es_prueba, ["q12_m3", "q12_por_m"]] = np.nan
    if modo == "ensayo":
        ajuste = df[df["particion"] == "entrenamiento"].copy()
        evaluar = df[df["particion"] == "validacion"].copy()
        assert ajuste["anio_primera_produccion"].between(2016, 2022).all() and len(ajuste) == 755
        assert (evaluar["anio_primera_produccion"] == 2023).all() and len(evaluar) == 232
    else:
        ajuste = df[df["particion"].isin(["entrenamiento", "validacion"])].copy()
        evaluar = df[es_prueba].copy()
        assert ajuste["anio_primera_produccion"].between(2016, 2023).all() and len(ajuste) == 987
        assert evaluar["anio_primera_produccion"].isin([2024, 2025]).all() and len(evaluar) == 619
        assert evaluar["q12_m3"].isna().all()
    assert ajuste["q12_m3"].notna().all()
    log(f"[OK] Tabla verificada: SHA-256 {obtenido[:12]}… · ajuste {len(ajuste)} pozos "
        f"({ajuste['anio_primera_produccion'].min()}–{ajuste['anio_primera_produccion'].max()}) · "
        f"a predecir {len(evaluar)} pozos ({sorted(int(a) for a in evaluar['anio_primera_produccion'].unique())})")
    return ajuste.reset_index(drop=True), evaluar.reset_index(drop=True), obtenido


# ---- 2. Los doce candidatos ----------------------------------------------------------------
def _modulo(nombre_archivo, alias):
    spec = importlib.util.spec_from_file_location(alias, Path(__file__).with_name(nombre_archivo))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def fabricas(bases):
    """Crea los estimadores. Los paquetes que no están en este entorno se importan solo si hacen falta."""
    F = {}
    if "ridge" in bases:
        F["ridge"] = (lambda p, s: Ridge(alpha=p["alpha"]), {"escalar": True})
    if "random_forest" in bases:
        from sklearn.ensemble import RandomForestRegressor
        F["random_forest"] = (lambda p, s: RandomForestRegressor(n_estimators=500, random_state=s,
                                                                 n_jobs=-1, **p), {})
    if "lightgbm" in bases:
        from lightgbm import LGBMRegressor   # mismos fijos que src/07_lightgbm.py
        F["lightgbm"] = (lambda p, s: LGBMRegressor(learning_rate=0.03, min_child_samples=20,
                                                    subsample=0.8, subsample_freq=1,
                                                    colsample_bytree=0.8, random_state=s,
                                                    deterministic=True, force_row_wise=True,
                                                    n_jobs=1, verbose=-1, **p), {})
    if "tabpfn" in bases:
        m = _modulo("08_tabpfn.py", "tabpfn08")
        F["tabpfn"] = (m.crear_estimador, {"preprocesar": c.preprocesador_crudo})
    if "tabicl" in bases:
        m = _modulo("08_tabicl.py", "tabicl08")
        F["tabicl"] = (m.crear_estimador, {"preprocesar": c.preprocesador_crudo})
    return F


def params_de(cfg, nombre):
    """Hiperparámetros fijados en la etapa 8 (los fundacionales usan los valores por defecto)."""
    base = nombre.split(" ")[0]
    p = cfg["candidatos_para_informar_en_prueba"][nombre]
    return {} if base in ("referencia_por_area", "tabpfn", "tabicl") else dict(p)


def referencia(ajuste, evaluar, forma):
    """Diseño §6.1: mediana por área de los pozos de ajuste (todos, la adenda 01 no la cambia);
    respaldo con la mediana general si el área tiene < 5 pozos."""
    q = ajuste["q12_m3"] if forma == "a" else ajuste["q12_m3"] / ajuste["rama_m"]
    n_area = ajuste.groupby("area").size()
    med_area = q.groupby(ajuste["area"]).median()
    general = float(q.median())
    ok = set(n_area[n_area >= c.MIN_POZOS_RESPALDO].index)
    respaldo = ~evaluar["area"].isin(ok)
    v = np.where(respaldo, general, evaluar["area"].map(med_area).astype(float))
    pred = v if forma == "a" else v * evaluar["rama_m"].values
    return pred, int(respaldo.sum()), general


def predecir_todos(cfg, modelos, ajuste, evaluar):
    """Devuelve {modelo: matriz pozos × semillas} con Q12 predicho en m³. `evaluar` no trae Q12."""
    F = fabricas({m.split(" ")[0] for m in modelos})
    PRED, info = {}, {}
    d_fit = c.para_ajuste(ajuste)                 # adenda 01: sin arranque irregular en el ajuste
    for nombre in modelos:
        t0 = time.time()
        base, forma = nombre.split(" ")[0], nombre[-2]
        if base == "referencia_por_area":
            pred, n_resp, general = referencia(ajuste, evaluar, forma)
            PRED[nombre] = pred[:, None]
            info[nombre] = {"pozos_por_respaldo": n_resp, "mediana_general": general,
                            "n_ajuste": len(ajuste)}
        else:
            crear, extra = F[base]
            semillas = c.SEMILLAS if base in CON_SEMILLAS else [0]
            params = params_de(cfg, nombre)
            cols = []
            for s in semillas:
                _, p = c.ajustar_y_predecir(crear, params, s, d_fit, evaluar, forma, **extra)
                assert np.isfinite(p).all() and (p > 0).all(), f"{nombre}: predicciones no válidas"
                cols.append(p)
            PRED[nombre] = np.column_stack(cols)
            info[nombre] = {"hiperparametros": params, "semillas": semillas, "n_ajuste": len(d_fit)}
        info[nombre]["segundos"] = round(time.time() - t0, 1)
        log(f"  {c.ETIQ[nombre]:<18} listo ({info[nombre]['segundos']} s, "
            f"{PRED[nombre].shape[1]} {'semillas' if PRED[nombre].shape[1] > 1 else 'corrida'})")
    return PRED, info


# ---- 3. Métricas, bootstrap y P2 (§7, §8.3, §10) --------------------------------------------
def periodos(d):
    out = {"total": np.ones(len(d), bool)}
    for a in sorted(d["anio_primera_produccion"].unique()):
        if (d["anio_primera_produccion"] != a).any():
            out[str(a)] = (d["anio_primera_produccion"] == a).values
    return out


def tabla_metricas(d, PRED):
    y = d["q12_m3"].values
    filas, por_semilla = [], []
    for nombre, P in PRED.items():
        for per, mask in periodos(d).items():
            ms = [c.metricas(y[mask], P[mask, k]) for k in range(P.shape[1])]
            for k, m in enumerate(ms):
                por_semilla.append({"modelo": nombre, "periodo": per,
                                    "semilla": c.SEMILLAS[k] if P.shape[1] > 1 else None, **m})
            fila = {"modelo": nombre, "periodo": per, "n_pozos": int(mask.sum()),
                    "semillas": "0–4 (promedio)" if P.shape[1] > 1 else "—"}
            for clave in ["mae_m3", "mediana_error_absoluto_m3", "mediana_error_relativo",
                          "sesgo_medio_m3", "r2"]:
                fila[clave] = float(np.mean([m[clave] for m in ms]))
            fila["mae_desvio_semillas_m3"] = float(np.std([m["mae_m3"] for m in ms], ddof=1)) \
                if P.shape[1] > 1 else 0.0
            filas.append(fila)
    return pd.DataFrame(filas), pd.DataFrame(por_semilla)


def tabla_bootstrap(d, PRED):
    """P1: cada candidato frente a la referencia (a), en total y por año, con el conteo de semillas
    en que la diferencia es significativa (diseño §9, bootstrap con cinco semillas)."""
    filas = []
    for per, mask in periodos(d).items():
        sub = d[mask].reset_index(drop=True)
        bs = c.Bootstrap(sub)
        Pref = PRED[REF][mask]
        for nombre in [m for m in c.ORDEN if m in PRED and m != REF]:
            P = PRED[nombre][mask]
            r = bs.comparar(nombre, P, REF, Pref)
            if P.shape[1] > 1:
                sig = sum(bs.comparar(nombre, P[:, [k]], REF, Pref)["significativa"]
                          for k in range(P.shape[1]))
                r["semillas_significativas"] = f"{sig}/{P.shape[1]}"
            else:
                r["semillas_significativas"] = ""
            filas.append({"periodo": per, "n_pozos": int(mask.sum()), **r})
    return pd.DataFrame(filas)


def tabla_p2(d, PRED):
    """§10, paso 4: forma (b) frente a (a) en todos los pozos y en rama > 3143 m."""
    filas = []
    subs = {"todos": np.ones(len(d), bool),
            f"rama > {c.UMBRAL_RAMA_LARGA} m": (d["rama_m"] > c.UMBRAL_RAMA_LARGA).values}
    y = d["q12_m3"].values
    for sname, mask in subs.items():
        sub = d[mask].reset_index(drop=True)
        bs = c.Bootstrap(sub)
        for base in ["referencia_por_area", "ridge", "random_forest", "lightgbm", "tabpfn", "tabicl"]:
            a, b = f"{base} (a)", f"{base} (b)"
            if a not in PRED or b not in PRED:
                continue
            Pa, Pb = PRED[a][mask], PRED[b][mask]
            r = bs.comparar(b, Pb, a, Pa)
            maes_a = np.abs(Pa - y[mask, None]).mean(0)
            maes_b = np.abs(Pb - y[mask, None]).mean(0)
            filas.append({"subconjunto": sname, "n_pozos": int(mask.sum()), "modelo_b": a,
                          "mae_a_m3": float(maes_a.mean()), "mae_b_m3": float(maes_b.mean()),
                          "mae_a_desvio_semillas_m3": float(maes_a.std(ddof=1)) if len(maes_a) > 1 else 0.0,
                          "mae_b_desvio_semillas_m3": float(maes_b.std(ddof=1)) if len(maes_b) > 1 else 0.0,
                          **{k: r[k] for k in ["diferencia_mae_m3", "ic95_inf_m3", "ic95_sup_m3",
                                               "significativa", "proporcion_replicas_a_mejor", "n_pad"]}})
    return pd.DataFrame(filas)


def tabla_subconjuntos(d, PRED):
    t = c7.tabla_subconjuntos(d, PRED)
    y = d["q12_m3"].values
    extra = []
    for per, mask in periodos(d).items():
        if per == "total":
            continue
        for mod, P in PRED.items():
            E = P[mask] - y[mask, None]
            maes = np.abs(E).mean(0)
            extra.append({"subconjunto": f"año {per}", "modelo": mod, "n_pozos": int(mask.sum()),
                          "mae_m3": float(maes.mean()),
                          "mae_desvio_semillas_m3": float(maes.std(ddof=1)) if P.shape[1] > 1 else 0.0,
                          "sesgo_medio_m3": float(E.mean(0).mean()),
                          "mediana_error_relativo": float(np.mean(np.median(np.abs(E) / y[mask, None], 0)))})
    return pd.concat([t, pd.DataFrame(extra)], ignore_index=True)


def salida_predicciones(d, PRED):
    filas = []
    for nombre, P in PRED.items():
        for k in range(P.shape[1]):
            o = d[["idpozo", "sigla", "anio_primera_produccion", "particion", "rama_m",
                   "operadora", "area", "pad"]].copy()
            o.insert(0, "semilla", c.SEMILLAS[k] if P.shape[1] > 1 else pd.NA)
            o.insert(0, "modelo", nombre)
            o["prediccion_q12_m3"] = P[:, k]
            o["observado_q12_m3"] = d["q12_m3"].values
            filas.append(o)
    out = pd.concat(filas, ignore_index=True)
    out["orden"] = out["modelo"].map({m: i for i, m in enumerate(c.ORDEN)})
    return out.sort_values(["orden", "semilla", "idpozo"]).drop(columns="orden")


# ---- 4. Gráfico de la prueba (figura de defensa F15) ----------------------------------------
def grafico_candidatos(met, bs, ruta, titulo):
    tot = met[met["periodo"] == "total"].set_index("modelo")
    mods = [m for m in c.ORDEN if m in tot.index]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.8), gridspec_kw={"width_ratios": [1.4, 1]})
    for i, m in enumerate(mods):
        v = tot.loc[m, "mae_m3"] / 1000
        ax1.bar(i, v, color=c.color(m), hatch="///" if c.es_b(m) else None, edgecolor="white",
                linewidth=0, alpha=1.0 if m in (REF, "tabpfn (a)") else 0.55)
        ax1.text(i, v + 0.2, f"{v:.1f}", ha="center", fontsize=8, color=c.TINTA,
                 fontweight="bold" if m in (REF, "tabpfn (a)") else "normal")
    ax1.set_xticks(range(len(mods)))
    ax1.set_xticklabels([c.ETIQ[m].replace("Random Forest", "RF").replace("Referencia", "Ref.")
                         for m in mods], fontsize=7.5, rotation=30, ha="right")
    ax1.set_ylim(0, tot["mae_m3"].max() / 1000 * 1.15)
    ax1.set_ylabel("MAE 2024–2025 (miles de m³)")
    ax1.set_title(titulo + "\nresaltados: principal = Referencia (a), secundario = TabPFN (a); "
                  "rayado = forma (b)", loc="left", fontsize=9.5, color=c.TINTA); c.estilo(ax1)
    b = bs[bs["periodo"] == "total"].reset_index(drop=True)
    for i, r in b.iterrows():
        ax2.errorbar(r["diferencia_mae_m3"] / 1000, i,
                     xerr=[[(r["diferencia_mae_m3"] - r["ic95_inf_m3"]) / 1000],
                           [(r["ic95_sup_m3"] - r["diferencia_mae_m3"]) / 1000]],
                     fmt="s" if c.es_b(r["modelo_a"]) else "o", color=c.color(r["modelo_a"]),
                     capsize=3, lw=1.4)
    ax2.axvline(0, color=c.GRIS, lw=1, ls="--")
    ax2.set_yticks(range(len(b))); ax2.set_yticklabels([c.ETIQ[m] for m in b["modelo_a"]], fontsize=8)
    ax2.set_ylim(len(b) - 0.5, -0.5)
    ax2.set_xlabel("MAE(candidato) − MAE(referencia (a)), miles de m³\n(IC 95 %, bootstrap por PAD)")
    ax2.set_title("P1: diferencia con la referencia (a)\n(a la izquierda del 0 = mejor que la curva tipo)",
                  loc="left", fontsize=9.5, color=c.TINTA); c.estilo(ax2)
    fig.tight_layout(); fig.savefig(ruta, dpi=160); plt.close(fig)


# ---- 5. Evaluación común --------------------------------------------------------------------
def evaluar_y_guardar(d, PRED, info, out, modo, extra_resumen):
    out.mkdir(parents=True, exist_ok=True)
    met, por_semilla = tabla_metricas(d, PRED)
    bs = tabla_bootstrap(d, PRED) if REF in PRED else pd.DataFrame()
    p2 = tabla_p2(d, PRED)
    subs = tabla_subconjuntos(d, PRED)
    salida_predicciones(d, PRED).to_csv(out / "predicciones.csv", index=False)
    met.round(4).to_csv(out / "09_metricas.csv", index=False)
    por_semilla.round(4).to_csv(out / "09_metricas_por_semilla.csv", index=False)
    if len(bs):
        bs.round(2).to_csv(out / "09_bootstrap_vs_referencia.csv", index=False)
    if len(p2):
        p2.round(2).to_csv(out / "09_p2_forma_b_vs_a.csv", index=False)
    subs.round(4).to_csv(out / "09_subconjuntos.csv", index=False)
    if len(bs):
        titulo = {"prueba": "Prueba 2024–2025 (una sola vez)",
                  "simulacro": "SIMULACRO con Q12 inventados — no son resultados",
                  "ensayo": "Ensayo: validación 2023 con el código de la prueba"}[modo]
        grafico_candidatos(met, bs, out / "09_candidatos.png", titulo)
    resumen = {"modo": modo, "fecha": datetime.now().astimezone().isoformat(timespec="seconds"),
               "modelos": list(PRED), "info_modelos": info,
               "metricas_total": met[met["periodo"] == "total"].set_index("modelo")
               [["mae_m3", "mae_desvio_semillas_m3", "sesgo_medio_m3", "r2"]].round(2).to_dict("index"),
               **extra_resumen}
    if len(bs):
        resumen["p1_vs_referencia_total"] = bs[bs["periodo"] == "total"].set_index("modelo_a")[
            ["diferencia_mae_m3", "ic95_inf_m3", "ic95_sup_m3", "significativa",
             "semillas_significativas"]].round(2).to_dict("index")
    (out / "09_resumen.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=2, default=str),
                                         encoding="utf-8")
    return met, bs, p2, resumen


def imprimir(met, bs, p2):
    tot = met[met["periodo"] == "total"]
    log("\nMAE por modelo (m³; promedio de semillas ± desvío):")
    for _, r in tot.iterrows():
        sd = f" ± {r['mae_desvio_semillas_m3']:.0f}" if r["mae_desvio_semillas_m3"] else ""
        log(f"  {c.ETIQ[r['modelo']]:<18} {r['mae_m3']:>10,.1f}{sd:<8} sesgo {r['sesgo_medio_m3']:>+10,.0f}"
            f"   R² {r['r2']:.3f}")
    if len(bs):
        log("\nP1 — MAE(candidato) − MAE(referencia (a)), IC 95 % bootstrap por PAD (total):")
        for _, r in bs[bs["periodo"] == "total"].iterrows():
            log(f"  {c.ETIQ[r['modelo_a']]:<18} {r['diferencia_mae_m3']:>+9,.0f} "
                f"[{r['ic95_inf_m3']:>+9,.0f}; {r['ic95_sup_m3']:>+9,.0f}]"
                f"{'  significativa' if r['significativa'] else ''}"
                f"{'  (' + r['semillas_significativas'] + ' semillas)' if r['semillas_significativas'] else ''}")
    if len(p2):
        log("\nP2 — forma (b) frente a (a):")
        for _, r in p2.iterrows():
            log(f"  {r['subconjunto']:<15} {c.ETIQ[r['modelo_b']].replace(' (a)', ''):<15} "
                f"(a) {r['mae_a_m3']:>9,.0f}  (b) {r['mae_b_m3']:>9,.0f}  "
                f"[{r['ic95_inf_m3']:>+8,.0f}; {r['ic95_sup_m3']:>+8,.0f}]{'  *' if r['significativa'] else ''}")


def versiones_entorno(modelos):
    extra = {}
    for paq in ["lightgbm", "tabpfn", "tabicl", "torch"]:
        v = version_o_nada(paq)
        if v:
            extra[paq] = v
    try:
        import torch
        extra["dispositivo"] = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu"
    except Exception:
        pass
    v = c.versiones(extra)
    distintas = {p: {"ahora": v.get(p), "etapa8": e} for p, e in VERSIONES_ETAPA8.items()
                 if v.get(p) is not None and v.get(p) != e}
    return v, distintas


# ---- 6. Modos -------------------------------------------------------------------------------
def modo_ensayo(cfg, sha_cfg, modelos):
    ajuste, evaluar, sha_t = leer_tabla(cfg, "ensayo")
    obs = evaluar["q12_m3"].values.copy()                 # 2023: validación, ya conocida
    log(f"\n[Ensayo] Entrena con 2016–2022 y evalúa en 2023 ({len(modelos)} modelos)")
    PRED, info = predecir_todos(cfg, modelos, ajuste, evaluar.drop(columns=["q12_m3", "q12_por_m"]))
    evaluar["q12_m3"] = obs
    v, distintas = versiones_entorno(modelos)
    met, bs, p2, _ = evaluar_y_guardar(evaluar, PRED, info, SALIDA["ensayo"], "ensayo",
                                       {"sha256_config": sha_cfg, "sha256_tabla": sha_t, "versiones": v})
    imprimir(met, bs, p2)
    # Comparación con la etapa 8
    e8 = pd.read_csv(VAL_ETAPA8).set_index("modelo")["mae_m3"]
    tot = met[met["periodo"] == "total"].set_index("modelo")["mae_m3"]
    filas, ok_todo = [], True
    log("\nComparación con la validación de la etapa 8 (MAE, m³):")
    for m in modelos:
        base = m.split(" ")[0]
        dif = tot[m] - e8[m]
        if base in DETERMINISTAS:
            ok = abs(dif) <= TOL_DETERMINISTA_M3
            estado = "coincide" if ok else "NO COINCIDE"
        else:
            ok = abs(dif) <= TOL_RELATIVA_SEMILLAS * e8[m]
            estado = "coincide" if abs(dif) <= 0.5 else ("dentro de la tolerancia" if ok else "FUERA DE TOLERANCIA")
        ok_todo &= bool(ok)
        filas.append({"modelo": m, "mae_etapa8_m3": e8[m], "mae_ensayo_m3": tot[m],
                      "diferencia_m3": dif, "estado": estado})
        log(f"  {c.ETIQ[m]:<18} etapa 8 {e8[m]:>10,.2f} · ensayo {tot[m]:>10,.2f} · dif {dif:>+8.2f}  {estado}")
    comp = pd.DataFrame(filas)
    comp.round(4).to_csv(SALIDA["ensayo"] / "09_ensayo_vs_etapa8.csv", index=False)
    sello = {"fecha": datetime.now().astimezone().isoformat(timespec="seconds"), "aprobado": ok_todo,
             "modelos": modelos, "sha256_config": sha_cfg, "sha256_tabla": sha_t,
             "versiones": v, "versiones_distintas_de_etapa8": distintas,
             "comparacion": comp.round(2).to_dict("records")}
    (SALIDA["ensayo"] / "09_ensayo.json").write_text(json.dumps(sello, ensure_ascii=False, indent=2),
                                                     encoding="utf-8")
    if distintas:
        log(f"\n[AVISO] Versiones distintas de las de la etapa 8: {distintas}")
    log(f"\n[{'OK' if ok_todo else 'ERROR'}] Ensayo {'aprobado' if ok_todo else 'NO aprobado'}"
        f" · resultados en {SALIDA['ensayo']}")
    return ok_todo


def modo_simulacro(cfg, sha_cfg, modelos):
    ajuste, evaluar, sha_t = leer_tabla(cfg, "simulacro")
    log(f"\n[Simulacro] Entrena con 2016–2023 y predice 2024–2025 ({len(modelos)} modelos)")
    PRED, info = predecir_todos(cfg, modelos, ajuste, evaluar.drop(columns=["q12_m3", "q12_por_m"]))
    # Observados INVENTADOS: Q12 sorteados con reposición del ajuste (no son los reales).
    rng = np.random.default_rng(RNG_SIMULACRO)
    evaluar["q12_m3"] = rng.choice(ajuste["q12_m3"].values, size=len(evaluar), replace=True)
    v, _ = versiones_entorno(modelos)
    met, bs, p2, _ = evaluar_y_guardar(evaluar, PRED, info, SALIDA["simulacro"], "simulacro",
                                       {"advertencia": "Q12 de prueba INVENTADOS: estas cifras no son resultados",
                                        "sha256_config": sha_cfg, "sha256_tabla": sha_t, "versiones": v})
    imprimir(met, bs, p2)
    log(f"\n[OK] Simulacro completo (cifras sin significado) · resultados en {SALIDA['simulacro']}")


def modo_prueba(cfg, sha_cfg, reejecucion):
    out = SALIDA["prueba"]
    apertura = out / "09_apertura.json"
    if apertura.exists() and not reejecucion:
        sys.exit(f"[ALTO] La prueba ya se abrió ({apertura}). Solo se vuelve a correr por un error de "
                 f"código, con --reejecucion \"motivo\" (diseño §10, paso 6).")
    modelos = list(c.ORDEN)
    # Un ensayo aprobado, con la misma configuración y los doce modelos, en este mismo entorno.
    ens = SALIDA["ensayo"] / "09_ensayo.json"
    if not ens.exists():
        sys.exit("[ALTO] Falta el ensayo: corré antes  python src/09_prueba.py --ensayo")
    sello = json.loads(ens.read_text(encoding="utf-8"))
    v, distintas = versiones_entorno(modelos)
    if not (sello["aprobado"] and sello["sha256_config"] == sha_cfg and set(sello["modelos"]) == set(modelos)):
        sys.exit("[ALTO] El ensayo no está aprobado para los doce modelos con esta configuración")
    if sello["versiones"].get("plataforma") != v.get("plataforma") or \
            any(sello["versiones"].get(p) != v.get(p) for p in ["scikit-learn", "lightgbm", "tabpfn", "tabicl"]):
        sys.exit("[ALTO] El ensayo se corrió en otro entorno o con otras versiones: repetilo acá")
    fabricas({m.split(" ")[0] for m in modelos})   # falla ANTES de leer nada si falta un paquete
    log(f"[OK] Ensayo aprobado el {sello['fecha']} en este entorno")

    ajuste, evaluar, sha_t = leer_tabla(cfg, "prueba")
    log(f"\n[Prueba] Entrena con 2016–2023 y predice los {len(evaluar)} pozos de 2024–2025 "
        f"(todavía sin leer su Q12)")
    t0 = time.time()
    PRED, info = predecir_todos(cfg, modelos, ajuste, evaluar.drop(columns=["q12_m3", "q12_por_m"]))
    for nombre, P in PRED.items():
        assert P.shape[0] == len(evaluar)

    # ---- Apertura: recién ahora se leen los Q12 observados de 2024–2025 ----
    obs = pd.read_csv(TABLA, usecols=["idpozo", "particion", "q12_m3"])
    obs = obs[obs["particion"] == "prueba"].set_index("idpozo")["q12_m3"]
    evaluar["q12_m3"] = obs.loc[evaluar["idpozo"]].values
    assert evaluar["q12_m3"].notna().all() and (evaluar["q12_m3"] > 0).all()
    previo = json.loads(apertura.read_text(encoding="utf-8")) if apertura.exists() else None
    out.mkdir(parents=True, exist_ok=True)
    registro = {"fecha_apertura": datetime.now().astimezone().isoformat(timespec="seconds"),
                "sha256_config": sha_cfg, "sha256_tabla": sha_t, "versiones": v,
                "versiones_distintas_de_etapa8": distintas, "ensayo": sello["fecha"],
                "reejecucion": reejecucion, "apertura_anterior": previo, "estado": "abierta"}
    apertura.write_text(json.dumps(registro, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"[APERTURA] Q12 de 2024–2025 leídos el {registro['fecha_apertura']} · sello en {apertura.name}")

    met, bs, p2, _ = evaluar_y_guardar(
        evaluar, PRED, info, out, "prueba",
        {"sha256_config": sha_cfg, "sha256_tabla": sha_t, "versiones": v,
         "modelo_principal": REF, "modelo_secundario": "tabpfn (a)",
         "reejecucion": reejecucion, "segundos": round(time.time() - t0)})
    imprimir(met, bs, p2)
    FIG_DEF.mkdir(parents=True, exist_ok=True)
    shutil.copy(out / "09_candidatos.png", FIG_DEF / "F15_prueba_candidatos.png")
    registro["estado"] = "completada"
    registro["fecha_fin"] = datetime.now().astimezone().isoformat(timespec="seconds")
    registro["sha256_predicciones"] = sha256(out / "predicciones.csv")
    apertura.write_text(json.dumps(registro, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"\n[OK] Prueba completa · resultados en {out} · figura de defensa F15")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--ensayo", action="store_true")
    g.add_argument("--simulacro", action="store_true")
    g.add_argument("--abrir-prueba", action="store_true")
    ap.add_argument("--modelos", help="solo para --ensayo y --simulacro: nombres cortos separados por coma "
                                      f"({', '.join(CORTOS)}); por defecto, los doce")
    ap.add_argument("--reejecucion", help="motivo de volver a correr la prueba (error de código)")
    a = ap.parse_args()
    cfg, sha_cfg = leer_config()
    if a.abrir_prueba:
        if a.modelos:
            sys.exit("[ALTO] La prueba corre siempre los doce candidatos")
        modo_prueba(cfg, sha_cfg, a.reejecucion)
        return
    modelos = list(c.ORDEN) if not a.modelos else [CORTOS[x.strip()] for x in a.modelos.split(",")]
    modelos = [m for m in c.ORDEN if m in modelos]
    if a.ensayo:
        ok = modo_ensayo(cfg, sha_cfg, modelos)
        sys.exit(0 if ok else 1)
    modo_simulacro(cfg, sha_cfg, modelos)


if __name__ == "__main__":
    main()
