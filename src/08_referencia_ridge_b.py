"""
Etapa 8 — Referencia por área (b) y Ridge (b), evaluación en validación 2023
TFI Vaca Muerta — Lucila Moreno (código generado con IA, Claude; ver declaración en 08_seleccion.md)

Forma (b) del objetivo (diseño §3.2): se predice la producción por metro de rama y se multiplica
por la rama del pozo.

- Referencia (b) (diseño §6.1): mediana de Q12/rama de los pozos de entrenamiento del área ×
  rama del pozo. Si el área tiene menos de 5 pozos de entrenamiento (o ninguno), se usa la mediana
  de Q12/rama de todo el entrenamiento. Igual que la referencia (a), usa los 755 pozos de
  entrenamiento: la adenda 01 no cambia la referencia.
- Ridge (b): mismo pipeline que la etapa 6 (con StandardScaler) sobre log(Q12/rama); `alpha`
  elegido con los pliegues 2021 y 2022 en la lista congelada {0,1; 1; 10; 100; 1000}; ajuste
  sin los pozos con arranque irregular (adenda 01). No tiene pasos aleatorios: una sola corrida.

Antes de calcular la forma (b), el script comprueba que el mismo código en forma (a) reproduce
Ridge (a) de la etapa 6 (alpha 100, MAE 11.272,06 m³).

No usa ninguna fila de prueba (2024-2025): se descartan al leer la tabla (07_comun.leer_datos).

Uso:  python src/08_referencia_ridge_b.py     (desde la carpeta vm/, o con VM_BASE=<ruta a vm>)
"""
import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge

_spec = importlib.util.spec_from_file_location("comun8", Path(__file__).with_name("08_comun.py"))
c = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(c)

REF_B, RIDGE_B = "referencia_por_area (b)", "ridge (b)"
GRILLA_RIDGE = [{"alpha": a} for a in c.ALPHAS_RIDGE]


def crear_ridge(params, semilla):
    return Ridge(alpha=params["alpha"])


train, val, sha = c.leer_datos()
y = val["q12_m3"].values
OUT = c.OUT

# ---- 0. Control: el código generalizado reproduce Ridge (a) de la etapa 6 -------------
_, cv_a, p_a = c.elegir_hiperparametros("ridge (a)", crear_ridge, GRILLA_RIDGE, train, "a",
                                        escalar=True, semillas=[0], log=lambda m: None)
_, pred_a = c.ajustar_y_predecir(crear_ridge, p_a, 0, c.para_ajuste(train), val, "a", escalar=True)
assert p_a["alpha"] == 100.0, f"alpha (a) = {p_a['alpha']}, la etapa 6 eligió 100"
assert np.max(np.abs(pred_a - val["pred_ridge"].values)) < 1e-4, "no se reproduce ridge.csv"
print(f"[OK] Control: el código de la etapa 8 en forma (a) reproduce Ridge (a) "
      f"(alpha 100; MAE {np.mean(np.abs(pred_a - y)):.2f} m³)")

# ---- 1. Referencia (b) -------------------------------------------------------------------
train = train.assign(q_por_m=train["q12_m3"] / train["rama_m"])
n_area = train.groupby("area").size()
med_area = train.groupby("area")["q_por_m"].median()
med_general = float(train["q_por_m"].median())
area_ok = set(n_area[n_area >= c.MIN_POZOS_RESPALDO].index)
val["usa_respaldo"] = ~val["area"].isin(area_ok)
val["q_por_m_ref"] = np.where(val["usa_respaldo"], med_general,
                              val["area"].map(med_area).astype(float))
pred_ref_b = val["q_por_m_ref"].values * val["rama_m"].values
print(f"[OK] Referencia (b): mediana general de Q12/rama = {med_general:.3f} m³/m; "
      f"{int(val['usa_respaldo'].sum())} pozos de validación por respaldo")
# el respaldo tiene que tocar exactamente los mismos pozos que en la referencia (a)
ref_a = pd.read_csv(OUT / "referencia.csv").set_index("idpozo").loc[val["idpozo"]]
assert int(val["usa_respaldo"].sum()) == 17, "el respaldo no coincide con la etapa 5 (17 pozos)"

# verificación manual de un pozo (se imprime para revisarlo a mano)
pv = val.iloc[0]
n_pv = int(n_area.get(pv["area"], 0))
print(f"[Verificación] Pozo {pv['idpozo']} ({pv['area']}, rama {pv['rama_m']:.0f} m): "
      f"{n_pv} pozos de entrenamiento en el área; mediana Q12/rama = {pv['q_por_m_ref']:.3f} m³/m; "
      f"predicción = {pv['q_por_m_ref']:.3f} × {pv['rama_m']:.1f} = {pred_ref_b[0]:.2f} m³ "
      f"(observado {pv['q12_m3']:.2f})")

# ---- 2. Ridge (b) -------------------------------------------------------------------------
det_b, cv_b, p_b = c.elegir_hiperparametros(RIDGE_B, crear_ridge, GRILLA_RIDGE, train, "b",
                                            escalar=True, semillas=[0], log=lambda m: None)
det_b.round(3).to_csv(OUT / "ridge_b_hiperparametros_detalle.csv", index=False)
cv_b.round(2).to_csv(OUT / "ridge_b_hiperparametros.csv", index=False)
print("\n--- Ridge (b): alpha con los pliegues 2021 y 2022 ---")
print(cv_b.round(1).to_string(index=False))
ajuste = c.para_ajuste(train)
m_b, pred_ridge_b = c.ajustar_y_predecir(crear_ridge, p_b, 0, ajuste, val, "b", escalar=True)
aj = ~train[c.c7.EXCLUIR_DEL_AJUSTE].values
mt = c.metricas(train["q12_m3"].values[aj], c.predecir(m_b, train, "b")[aj])
print(f"[OK] Ridge (b): alpha {p_b['alpha']:g}; ajuste con {len(ajuste)} pozos; "
      f"MAE de entrenamiento {mt['mae_m3']:.0f} m³ (R² {mt['r2']:.3f})")

# coeficientes (sobre variables estandarizadas; log(Q12/rama))
prep = m_b.named_steps["prep"]
nombres = list(c.NUMERICAS) + list(prep.named_transformers_["cat"].named_steps["onehot"]
                                   .get_feature_names_out(c.CATEGORICAS))
coef = pd.DataFrame({"variable": nombres, "coeficiente": m_b.named_steps["modelo"].coef_})
coef["efecto_pct"] = (np.exp(coef["coeficiente"]) - 1) * 100
coef.reindex(coef["coeficiente"].abs().sort_values(ascending=False).index) \
    .round(5).to_csv(OUT / "ridge_b_coeficientes.csv", index=False)

# ---- 3. Salidas, métricas y bootstrap -----------------------------------------------------
c.salida_predicciones(REF_B, val, pred_ref_b[:, None]).assign(
    usa_respaldo=lambda d: d["idpozo"].map(val.set_index("idpozo")["usa_respaldo"])) \
    .to_csv(OUT / "referencia_b.csv", index=False)
c.salida_predicciones(RIDGE_B, val, pred_ridge_b[:, None]).to_csv(OUT / "ridge_b.csv", index=False)

tabla = pd.DataFrame([
    {"modelo": c.REF, **c.metricas(y, val["pred_referencia"].values)},
    {"modelo": REF_B, **c.metricas(y, pred_ref_b)},
    {"modelo": c.RIDGE, **c.metricas(y, val["pred_ridge"].values)},
    {"modelo": RIDGE_B, **c.metricas(y, pred_ridge_b)}])
tabla.round(4).to_csv(OUT / "referencia_ridge_b_metricas.csv", index=False)
print("\n--- Validación 2023 ---")
print(tabla.round(3).to_string(index=False))

bs = c.Bootstrap(val)
c.verificar_bootstrap_etapa6(bs, val)
Pref, Prid = val[["pred_referencia"]].values, val[["pred_ridge"]].values
boot = pd.DataFrame([bs.comparar(REF_B, pred_ref_b[:, None], c.REF, Pref),
                     bs.comparar(RIDGE_B, pred_ridge_b[:, None], c.REF, Pref),
                     bs.comparar(RIDGE_B, pred_ridge_b[:, None], c.RIDGE, Prid)])
boot.round(2).to_csv(OUT / "referencia_ridge_b_bootstrap.csv", index=False)
print("\n--- Bootstrap por PAD (a − b) ---")
print(boot.round(1).to_string(index=False))

sub = c.tabla_subconjuntos(val, {c.REF: Pref, REF_B: pred_ref_b[:, None],
                                 c.RIDGE: Prid, RIDGE_B: pred_ridge_b[:, None]})
sub.round(4).to_csv(OUT / "referencia_ridge_b_subconjuntos.csv", index=False)
print("\n--- Subconjuntos ---")
print(sub[sub["subconjunto"].isin(["todos", f"rama > {c.UMBRAL_RAMA_LARGA} m", "YPF",
                                   "resto de operadoras"])].round(1).to_string(index=False))

# ---- 4. Curva de rama del pozo típico ------------------------------------------------------
curva = c.pozo_tipico_con_ramas(train, c.RAMAS_CURVA)
area_tip = curva["area"].iat[0]
qm_tip = med_area[area_tip] if area_tip in area_ok else med_general
curva_out = pd.DataFrame({"rama_m": c.RAMAS_CURVA,
                          c.REF: ref_a.loc[ref_a["area"] == area_tip, "prediccion_q12_m3"].iat[0]
                          if (ref_a["area"] == area_tip).any() else np.nan,
                          REF_B: qm_tip * c.RAMAS_CURVA,
                          RIDGE_B: c.predecir(m_b, curva, "b")})
curva_out.round(1).to_csv(OUT / "referencia_ridge_b_curva_rama.csv", index=False)

with open(OUT / "referencia_ridge_b_resumen.json", "w", encoding="utf-8") as f:
    json.dump({"versiones": c.versiones(), "sha256_tabla": sha,
               "referencia_b": {"mediana_general_q12_por_m": med_general,
                                "umbral_respaldo": c.MIN_POZOS_RESPALDO,
                                "pozos_validacion_respaldo": int(val["usa_respaldo"].sum()),
                                "area_pozo_tipico": area_tip, "q12_por_m_pozo_tipico": float(qm_tip)},
               "ridge_b": {"grilla": GRILLA_RIDGE, "alpha_elegido": p_b["alpha"],
                           "pliegues": cv_b.to_dict(orient="records"),
                           "entrenamiento": mt, "n_ajuste": len(ajuste)},
               "control_ridge_a": {"alpha": p_a["alpha"], "mae_m3": float(np.mean(np.abs(pred_a - y)))},
               "metricas_validacion": tabla.set_index("modelo").to_dict(orient="index"),
               "bootstrap": boot.to_dict(orient="records")}, f, ensure_ascii=False, indent=2, default=str)
print(f"\n[OK] Listo. Resultados en {OUT} (referencia_b*, ridge_b*, referencia_ridge_b_*)")
