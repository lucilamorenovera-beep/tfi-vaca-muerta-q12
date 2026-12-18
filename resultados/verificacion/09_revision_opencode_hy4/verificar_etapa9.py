"""Verificacion independiente (OpenCode/Hy4) de la etapa 9 del TFI Vaca Muerta.

Recalcula desde resultados/prueba/predicciones.csv, sin usar el codigo del proyecto:
  - SHA-256 del archivo de predicciones
  - MAE por modelo (total y por anio), promediando semillas
  - P1: MAE(candidato) - MAE(referencia (a)) y bootstrap por PAD (2000 replicas, semilla 2026)
  - prediccion de la referencia (a) para el pozo 164860 (mediana por area, 2016-2023)
  - coincidencia de los observados con tabla_pozos.csv
Compara con 09_metricas.csv, 09_bootstrap_vs_referencia.csv y 09_resumen.json.
"""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parents[3]  # raíz del repositorio
P = BASE / "resultados/prueba"
TABLA = BASE / "datos/procesados/tabla_pozos.csv"
N_BOOT, SEMILLA_BOOT = 2000, 2026

lineas = []


def log(s=""):
    print(s, flush=True)
    lineas.append(str(s))


sha = hashlib.sha256((P / "predicciones.csv").read_bytes()).hexdigest()
log("SHA-256 predicciones.csv: " + sha)
log("SHA-256 registrado en 09_apertura.json: "
    + json.loads((P / "09_apertura.json").read_text(encoding="utf-8"))["sha256_predicciones"])
log("Coincide: " + str(sha == json.loads((P / "09_apertura.json").read_text(encoding="utf-8"))["sha256_predicciones"]))

df = pd.read_csv(P / "predicciones.csv")
log("\nFilas: %d · modelos: %d · pozos: %d" % (len(df), df["modelo"].nunique(), df["idpozo"].nunique()))
log("Particiones: " + str(df["particion"].unique().tolist()))
log("Anios: " + str(sorted(df["anio_primera_produccion"].unique().tolist())))
log("Semillas por modelo:\n" + df.groupby("modelo")["semilla"].agg(
    n="count", valores=lambda s: sorted(s.dropna().unique().tolist())).to_string())

# --- observados contra la tabla -------------------------------------------------------
tab = pd.read_csv(TABLA)
obs_tabla = tab.loc[tab["particion"] == "prueba"].set_index("idpozo")["q12_m3"]
obs_pred = df.groupby("idpozo")["observado_q12_m3"].first()
comunes = obs_pred.index.intersection(obs_tabla.index)
dif_max = float((obs_pred.loc[comunes] - obs_tabla.loc[comunes]).abs().max())
log("\nObservados: %d pozos en comun, diferencia maxima con tabla_pozos.csv = %.6g m3" % (len(comunes), dif_max))

# --- matrices pozos x semillas y maestro de pozos -------------------------------------
maestro = (df.sort_values(["idpozo", "semilla"], na_position="first")
             .groupby("idpozo", as_index=False)
             .agg(anio=("anio_primera_produccion", "first"),
                  pad=("pad", "first"),
                  area=("area", "first"),
                  rama=("rama_m", "first"),
                  y=("observado_q12_m3", "first")))
ids = maestro["idpozo"].tolist()
y = maestro["y"].values
anio = maestro["anio"].values

PRED = {}
for nombre, g in df.groupby("modelo"):
    ancho = g.pivot(index="idpozo", columns="semilla", values="prediccion_q12_m3").loc[ids]
    assert ancho.notna().all().all(), nombre
    PRED[nombre] = ancho.values
    assert (g.groupby("idpozo")["observado_q12_m3"].nunique() == 1).all(), nombre

# --- MAE total y por anio --------------------------------------------------------------
log("\n=== MAE recalculado (m3) ===")
filas = []
for nombre, M in PRED.items():
    for per, mask in [("total", np.ones(len(y), bool))] + [
            (str(a), anio == a) for a in sorted(set(anio))]:
        maes = np.abs(M[mask] - y[mask, None]).mean(0)
        filas.append({"modelo": nombre, "periodo": per, "n": int(mask.sum()),
                      "mae": float(maes.mean()), "desvio": float(maes.std(ddof=1)) if len(maes) > 1 else 0.0})
rec = pd.DataFrame(filas)

oficial = pd.read_csv(P / "09_metricas.csv")
cmp = rec.merge(oficial[["modelo", "periodo", "n_pozos", "mae_m3"]],
                on=["modelo", "periodo"], how="left", suffixes=("_rec", "_of"))
cmp["dif"] = cmp["mae"] - cmp["mae_m3"]
log("MAE total (recalculado | oficial | diferencia):")
for _, r in cmp[cmp["periodo"] == "total"].iterrows():
    log("  %-26s %12.2f | %12.2f | %+.6g" % (r["modelo"], r["mae"], r["mae_m3"], r["dif"]))
log("Diferencia maxima en todas las filas (total + por anio): %.6g m3" % cmp["dif"].abs().max())

# --- Bootstrap por PAD ----------------------------------------------------------------
pad_ids, pad_idx = np.unique(maestro["pad"].values, return_inverse=True)
rng = np.random.default_rng(SEMILLA_BOOT)
sorteo = rng.integers(0, len(pad_ids), size=(N_BOOT, len(pad_ids)))
n_rep = np.bincount(pad_idx)[sorteo].sum(1)


def mae_replicas(M):
    E = np.abs(M - y[:, None])
    S = np.stack([np.bincount(pad_idx, weights=E[:, k], minlength=len(pad_ids))
                  for k in range(E.shape[1])], axis=1)
    return (S[sorteo].sum(1) / n_rep[:, None]).mean(1)


REF = "referencia_por_area (a)"
Pref = PRED[REF]
log("\n=== P1: diferencia con la referencia (a), bootstrap por PAD ===")
log("PAD: %d · replicas: %d · semilla: %d" % (len(pad_ids), N_BOOT, SEMILLA_BOOT))
bof = pd.read_csv(P / "09_bootstrap_vs_referencia.csv")
bof_tot = bof[bof["periodo"] == "total"].set_index("modelo_a")
log("%-26s %12s %12s %12s  %s" % ("modelo", "diferencia", "IC inf", "IC sup", "signif."))
for nombre in [m for m in PRED if m != REF]:
    dif = mae_replicas(PRED[nombre]) - mae_replicas(Pref)
    obs = np.abs(PRED[nombre] - y[:, None]).mean() - np.abs(Pref - y[:, None]).mean()
    lo, hi = np.percentile(dif, [2.5, 97.5])
    sig = bool(lo > 0 or hi < 0)
    o = bof_tot.loc[nombre]
    chk = (abs(obs - o["diferencia_mae_m3"]) < 0.02 and abs(lo - o["ic95_inf_m3"]) < 0.02
           and abs(hi - o["ic95_sup_m3"]) < 0.02 and sig == bool(o["significativa"]))
    log("  %-26s %12.2f %12.2f %12.2f  %-5s  oficial %+9.2f [%+9.2f; %+9.2f] %-5s %s"
        % (nombre, obs, lo, hi, str(sig), o["diferencia_mae_m3"], o["ic95_inf_m3"],
           o["ic95_sup_m3"], str(bool(o["significativa"])), "OK" if chk else "DIFIERE"))

# --- pozo 164860 ----------------------------------------------------------------------
log("\n=== Pozo 164860 (referencia (a)) ===")
p164 = df[(df["modelo"] == REF) & (df["idpozo"] == 164860)]
if len(p164):
    log("prediccion en predicciones.csv: %.2f m3" % p164["prediccion_q12_m3"].iloc[0])
    area = p164["area"].iloc[0]
    entrenamiento = tab[(tab["particion"] != "prueba") & (tab["area"] == area)]
    log("area: %s · pozos 2016-2023: %d · mediana Q12: %.2f m3"
        % (area, len(entrenamiento), entrenamiento["q12_m3"].median()))
    log("Coincide: " + str(abs(p164["prediccion_q12_m3"].iloc[0] - entrenamiento["q12_m3"].median()) < 0.01))

# --- referencia: respaldo y mediana general -------------------------------------------
ent = tab[tab["particion"] != "prueba"]
n_area = ent.groupby("area").size()
general = float(ent["q12_m3"].median())
resp = ~maestro["area"].isin(set(n_area[n_area >= 5].index))
log("\n=== Referencia (a): respaldo ===")
log("mediana general 2016-2023: %.2f m3 (resumen.json: %s)"
    % (general, json.loads((P / "09_resumen.json").read_text(encoding="utf-8"))["info_modelos"][REF]["mediana_general"]))
log("pozos de prueba con respaldo: %d (resumen.json: %s)"
    % (int(resp.sum()), json.loads((P / "09_resumen.json").read_text(encoding="utf-8"))["info_modelos"][REF]["pozos_por_respaldo"]))
pred_ref_esperada = np.where(resp, general, maestro["area"].map(ent.groupby("area")["q12_m3"].median()).astype(float))
log("diferencia maxima entre prediccion esperada y guardada: %.6g m3"
    % float(np.abs(pred_ref_esperada - PRED[REF][:, 0]).max()))

Path(__file__).with_name("verificacion_etapa9_log.txt").write_text(
    "\n".join(lineas) + "\n", encoding="utf-8")
