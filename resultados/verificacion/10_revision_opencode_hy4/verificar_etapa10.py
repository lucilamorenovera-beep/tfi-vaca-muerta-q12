"""Verificacion independiente (OpenCode/Hy4) de la etapa 10 del TFI Vaca Muerta.

Recalcula desde predicciones.csv, predicciones del ensayo y tabla_pozos.csv, con codigo propio.
"""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parents[3]  # raíz del repositorio
AN = BASE / "resultados/analisis"
PR = BASE / "resultados/prueba"
TAB = BASE / "datos/procesados/tabla_pozos.csv"
REF, REF_B, TPF, RFB = "referencia_por_area (a)", "referencia_por_area (b)", "tabpfn (a)", "random_forest (b)"
N_BOOT, SEMILLA_BOOT = 2000, 2026

lineas = []


def log(s=""):
    print(s, flush=True)
    lineas.append(str(s))


def sha(r):
    return hashlib.sha256(Path(r).read_bytes()).hexdigest()


ap = json.loads((PR / "09_apertura.json").read_text(encoding="utf-8"))
log("SHA tabla: %s (oficial %s)" % (sha(TAB)[:12], ap["sha256_tabla"][:12]))
log("SHA predicciones: %s (sello %s)" % (sha(PR / "predicciones.csv")[:12], ap["sha256_predicciones"][:12]))

t = pd.read_csv(TAB)
p = pd.read_csv(PR / "predicciones.csv")
e = pd.read_csv(PR.parent / "prueba_ensayo" / "predicciones.csv")
d = t[t["particion"] == "prueba"].sort_values("idpozo").reset_index(drop=True)
ajuste = t[t["particion"] != "prueba"]
y = d["q12_m3"].values
ids = d["idpozo"].values


def matrices(df, orden_ids):
    out = {}
    for m, g in df.groupby("modelo"):
        w = g.pivot_table(index="idpozo", columns=g["semilla"].fillna(-1), values="prediccion_q12_m3")
        out[m] = w.loc[orden_ids].values
    return out


M = matrices(p, ids)
ids23 = sorted(e["idpozo"].unique())
y23 = e.drop_duplicates("idpozo").set_index("idpozo").loc[ids23, "observado_q12_m3"].values
M23 = matrices(e, ids23)


def res(P, yy):
    E = P - yy[:, None]
    return float(np.abs(E).mean(0).mean()), float(E.mean())


# --- 1. Control MAE referencia -------------------------------------------------------
mae_ref, _ = res(M[REF], y)
log("\n[Control] MAE referencia (a): %.2f m3 (etapa 9: 13087.44)" % mae_ref)

# --- 2. Dispersion: porcentajes dentro de bandas -------------------------------------
log("\n=== §3  Predicho vs observado: bandas ===")
log("%-12s %6s %10s %10s %14s" % ("modelo", "anio", "dentro25", "dentro50", ">2x o <1/2"))
disp = []
for anio in [2024, 2025]:
    mask = (d["anio_primera_produccion"] == anio).values
    for m in [REF, TPF]:
        yh = M[m][mask].mean(1)
        r = np.abs(yh - y[mask]) / y[mask]
        v25, v50, v2 = float(np.mean(r <= .25)), float(np.mean(r <= .5)), float(np.mean((yh > 2*y[mask]) | (yh < .5*y[mask])))
        disp.append((m, anio, v25, v50, v2))
        log("%-12s %6d %9.0f%% %9.0f%% %13.0f%%" % (m.replace("referencia_por_area (a)", "Referencia"), anio, 100*v25, 100*v50, 100*v2))

# --- 3. Quinto de pozos segun Q12 observado ------------------------------------------
log("\n=== §3  Compresion por quinto de Q12 observado ===")
q = pd.qcut(y, 5, labels=[1, 2, 3, 4, 5])
log("%-6s %10s %12s %12s %12s" % ("quinto", "mediana Q12", "sesgo Ref", "sesgo TabPFN", "sesgo RF(b)"))
for k in [1, 3, 5]:
    mask = (np.asarray(q) == k)
    ses = [res(M[m][mask], y[mask])[1] for m in [REF, TPF, RFB]]
    log("%-6d %10.0f %12.0f %12.0f %12.0f" % (k, np.median(y[mask]), *ses))

# --- 4. Sesgo por anio ---------------------------------------------------------------
log("\n=== §4  Sesgo medio por anio ===")
log("%-22s %12s %12s %12s" % ("modelo", "2023", "2024", "2025"))
for m in [REF, "ridge (a)", "ridge (b)", "random_forest (a)", "lightgbm (a)", TPF]:
    vals = [res(M23[m], y23)[1]]
    for anio in [2024, 2025]:
        mask = (d["anio_primera_produccion"] == anio).values
        vals.append(res(M[m][mask], y[mask])[1])
    log("%-22s %12.0f %12.0f %12.0f" % (m, *vals))

# --- 5. Rama relativa ----------------------------------------------------------------
n_area = ajuste.groupby("area").size()
ok = set(n_area[n_area >= 5].index)
med_rama = ajuste.groupby("area")["rama_m"].median()
mask_rel = d["area"].isin(ok).values
rel = (d["rama_m"] / d["area"].map(med_rama)).values
corr = float(np.corrcoef(rel[mask_rel], M[REF][mask_rel, 0] - y[mask_rel])[0, 1])
med_anio = d[mask_rel].assign(rel=rel[mask_rel]).groupby("anio_primera_produccion")["rel"].median()
log("\n=== §5.2  Rama relativa ===")
log("pozos: %d · correlacion: %.4f · mediana rel 2024: %.4f · 2025: %.4f"
    % (mask_rel.sum(), corr, med_anio[2024], med_anio[2025]))
qr = pd.qcut(rel[mask_rel], 5)
sub = d[mask_rel].reset_index(drop=True)
yr = sub["q12_m3"].values
log("%-14s %12s %12s" % ("quintil", "sesgo Ref", "sesgo TabPFN"))
for k in range(5):
    mm = (qr.codes == k)
    sr = res(M[REF][mask_rel][mm], yr[mm])[1]
    st = res(M[TPF][mask_rel][mm], yr[mm])[1]
    log("%-14s %12.0f %12.0f" % (str(qr.categories[k]), sr, st))

# --- 6. 9 pozos de rama extrema ------------------------------------------------------
mask_ext = (d["rama_m"] > 4477).values
log("\n=== §5.3  9 pozos con rama > 4477 m ===")
for m in [REF, REF_B, "ridge (a)", "ridge (b)", RFB, "lightgbm (a)", TPF]:
    log("  %-22s MAE %10.0f" % (m, res(M[m][mask_ext], y[mask_ext])[0]))

# --- 7. Operadora --------------------------------------------------------------------
log("\n=== §6  Operadora (n, MAE Ref/Ridge b/RF b/TabPFN, sesgo TabPFN) ===")
ops = ["YPF S.A.", "VISTA", "PAN AMERICAN ENERGY", "SHELL ARGENTINA S.A.", "CHEVRON ARGENTINA S.R.L.",
       "PAMPA ENERGIA S.A.", "KILWER S.A.", "TECPETROL S.A."]
for op in ops + ["RESTO"]:
    mask = (d["operadora"] != "YPF S.A.").values if op == "RESTO" else (d["operadora"] == op).values
    maes = [res(M[m][mask], y[mask])[0] for m in [REF, "ridge (b)", RFB, TPF]]
    ses = res(M[TPF][mask], y[mask])[1]
    log("  %-24s n=%3d  %8.0f %8.0f %8.0f %8.0f  sesgo %+8.0f" % (op[:24], mask.sum(), *maes, ses))

# --- Bootstrap por PAD (replica del metodo del proyecto) -----------------------------
def bootstrap(mask, a, b):
    sub = d[mask].reset_index(drop=True)
    yy = sub["q12_m3"].values
    pad_ids, pad_idx = np.unique(sub["pad"].values, return_inverse=True)
    rng = np.random.default_rng(SEMILLA_BOOT)
    sorteo = rng.integers(0, len(pad_ids), size=(N_BOOT, len(pad_ids)))
    nrep = np.bincount(pad_idx)[sorteo].sum(1)

    def mae_rep(P):
        E = np.abs(P - yy[:, None])
        S = np.stack([np.bincount(pad_idx, weights=E[:, k], minlength=len(pad_ids))
                      for k in range(E.shape[1])], axis=1)
        return (S[sorteo].sum(1) / nrep[:, None]).mean(1)

    dif = mae_rep(M[a][mask]) - mae_rep(M[b][mask])
    obs = res(M[a][mask], yy)[0] - res(M[b][mask], yy)[0]
    lo, hi = np.percentile(dif, [2.5, 97.5])
    return obs, lo, hi, bool(lo > 0 or hi < 0), len(pad_ids)


log("\n=== §6  Bootstrap TabPFN/RF/Ridge(b) vs referencia ===")
for gname in ["YPF S.A.", "RESTO"]:
    mask = (d["operadora"] != "YPF S.A.").values if gname == "RESTO" else (d["operadora"] == gname).values
    for m in [TPF, RFB, "ridge (b)"]:
        o, lo, hi, sig, npad = bootstrap(mask, m, REF)
        log("  %-9s %-12s %+8.0f [%+8.0f; %+8.0f] sig=%s (%d PAD)" % (gname, m, o, lo, hi, sig, npad))

# --- 8. Respaldo ---------------------------------------------------------------------
resp = ~d["area"].isin(ok).values
nuevas = ~d["area"].isin(set(n_area.index)).values
log("\n=== §7  Respaldo ===")
for gname, mask in [("respaldo", resp), ("5 o mas", ~resp), ("sin previos", nuevas)]:
    maes = [res(M[m][mask], y[mask])[0] for m in [REF, "ridge (b)", RFB, TPF]]
    log("  %-12s n=%3d  Ref %8.0f  Ridge(b) %8.0f  RF(b) %8.0f  TabPFN %8.0f" % (gname, mask.sum(), *maes))
o, lo, hi, sig, npad = bootstrap(resp, TPF, REF)
log("  bootstrap TabPFN-Ref respaldo: %+8.0f [%+8.0f; %+8.0f] sig=%s (%d PAD)" % (o, lo, hi, sig, npad))
o, lo, hi, sig, npad = bootstrap(~resp, TPF, REF)
log("  bootstrap TabPFN-Ref resto:    %+8.0f [%+8.0f; %+8.0f] sig=%s (%d PAD)" % (o, lo, hi, sig, npad))

# --- 9. Meses en cero ---------------------------------------------------------------
mc = d["meses_cero"].values
log("\n=== §8  Meses en cero ===")
for gname, mask in [("0", mc == 0), ("1 o 2", (mc >= 1) & (mc <= 2)), ("3 o mas", mc >= 3)]:
    maes = [res(M[m][mask], y[mask])[0] for m in [REF, "ridge (b)", RFB, TPF]]
    log("  %-7s n=%3d  Ref %8.0f  Ridge(b) %8.0f  RF(b) %8.0f  TabPFN %8.0f" % (gname, mask.sum(), *maes))

# --- 10. §13  Subgrupo de 254 pozos --------------------------------------------------
typ = ((d["operadora"] == "YPF S.A.").values & (d["rama_m"].between(2000, 4000)).values
       & d["area"].isin(ok).values & (mc == 0))
log("\n=== §13  Subgrupo tipico (YPF, rama 2000-4000, area>=5, meses_cero=0) ===")
for m in [REF, TPF]:
    yh = M[m][typ].mean(1)
    log("  %-10s n=%3d  MAE %8.0f  dentro25 %.0f%%" % (m, typ.sum(), res(M[m][typ], y[typ])[0],
                                                      100*np.mean(np.abs(yh - y[typ])/y[typ] <= .25)))

# --- 11. §11  P3 de la referencia ----------------------------------------------------
train24 = t[t["anio_primera_produccion"] <= 2024]
eval25 = t[(t["particion"] == "prueba") & (t["anio_primera_produccion"] == 2025)].sort_values("idpozo")
n24 = train24.groupby("area").size()
ok24 = set(n24[n24 >= 5].index)
gen = float(train24["q12_m3"].median())
med24 = train24.groupby("area")["q12_m3"].median()
resp25 = ~eval25["area"].isin(ok24).values
pred25 = np.where(resp25, gen, eval25["area"].map(med24).astype(float))
mae25 = float(np.abs(pred25 - eval25["q12_m3"].values).mean())
resp23 = ~eval25["area"].isin(ok).values
log("\n=== §11  P3 referencia (a) ===")
log("  MAE 2025 sin reentrenar: %.2f · reentrenado 2016-2024: %.2f · diferencia %.2f"
    % (res(M[REF][(d["anio_primera_produccion"] == 2025).values], y[(d["anio_primera_produccion"] == 2025).values])[0], mae25, mae25 - res(M[REF][(d["anio_primera_produccion"] == 2025).values], y[(d["anio_primera_produccion"] == 2025).values])[0]))
log("  pozos de 2025 por respaldo: %d (2016-2023) -> %d (2016-2024)" % (resp23.sum(), resp25.sum()))

Path(__file__).with_name("verificacion_etapa10_log.txt").write_text(
    "\n".join(lineas) + "\n", encoding="utf-8")
