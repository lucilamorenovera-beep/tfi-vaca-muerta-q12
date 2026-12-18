"""
Router · Etapa 1 — Diagnóstico descriptivo por tipo de pozo (SOLO validación 2023)
TFI Vaca Muerta — Lucila Moreno (código generado con IA, Claude; declaración en
vm/documentacion/08_router_adenda.md cuando se escriba, consigna §8).

Qué hace
- Lee los 12 candidatos de la etapa 8 (predicciones de validación 2023 ya guardadas; no
  reentrena nada) y la tabla de pozos (verifica la SHA-256 y descarta la prueba al leer).
- Para cada grupo de pozos calcula el MAE de los 12 candidatos (promedio de las 5 semillas
  donde corresponde), elige el de menor MAE y lo compara con la referencia (a) con el
  bootstrap pareado por PAD del diseño §8.3 (2000 réplicas, semilla 2026), sorteando solo
  los PAD que tienen pozos en el grupo.
- Guarda resultados/router/diagnostico_grupos.csv (una fila por grupo) y
  resultados/router/diagnostico_grupos_detalle.csv (los 12 candidatos por grupo).

Advertencias (también en el CSV)
- Es exploración, no evidencia: elegir el mejor de 12 en cada grupo, después de ver la
  validación, es una comparación post-hoc. La validación 2023 ya se usó para elegir en la
  etapa 8; esta tabla NO se usa para decidir el router (eso se hace con los pliegues
  2021 y 2022, etapa 2 del router).
- Grupos con menos de 30 pozos se marcan; con menos de 10 pozos o menos de 5 PAD no se
  calcula intervalo.
"""

import hashlib
import os
from pathlib import Path

import numpy as np
import pandas as pd

BASE = Path(os.environ.get("VM_BASE", Path(__file__).resolve().parents[1]))
TABLA = BASE / "datos/procesados/tabla_pozos.csv"
SHA = BASE / "datos/procesados/tabla_pozos.sha256"
VAL = BASE / "resultados/validacion"
OUT = BASE / "resultados/router"
OUT.mkdir(parents=True, exist_ok=True)

N_BOOT, SEMILLA_BOOT = 2000, 2026
UMBRAL_RAMA = 3143
YPF = "YPF S.A."
REF = "referencia_por_area (a)"
MIN_N_ADVERTENCIA, MIN_N_IC, MIN_PAD_IC = 30, 10, 5

CANDIDATOS = {  # modelo -> archivo (orden de simplicidad del diseño §9 / etapa 8)
    "referencia_por_area (a)": "referencia.csv",
    "referencia_por_area (b)": "referencia_b.csv",
    "ridge (a)": "ridge.csv", "ridge (b)": "ridge_b.csv",
    "random_forest (a)": "random_forest.csv", "random_forest (b)": "random_forest_b.csv",
    "lightgbm (a)": "lightgbm.csv", "lightgbm (b)": "lightgbm_b.csv",
    "tabpfn (a)": "tabpfn_a.csv", "tabpfn (b)": "tabpfn_b.csv",
    "tabicl (a)": "tabicl_a.csv", "tabicl (b)": "tabicl_b.csv",
}


def leer():
    esperado = SHA.read_text().split()[0]
    obtenido = hashlib.sha256(TABLA.read_bytes()).hexdigest()
    assert esperado == obtenido, f"SHA-256 no coincide: {obtenido}"
    df = pd.read_csv(TABLA)
    val = df[df["particion"] == "validacion"].reset_index(drop=True)  # prueba descartada
    del df
    assert (val["anio_primera_produccion"] == 2023).all() and len(val) == 232
    pred = {}
    for mod, arch in CANDIDATOS.items():
        p = pd.read_csv(VAL / arch)
        if "semilla" not in p.columns:
            p["semilla"] = 0
        m = p.pivot(index="idpozo", columns="semilla", values="prediccion_q12_m3")
        m = m.reindex(val["idpozo"].values)
        assert m.notna().all().all(), mod
        obs = p.drop_duplicates("idpozo").set_index("idpozo")["observado_q12_m3"].reindex(val["idpozo"])
        assert np.allclose(obs.values, val["q12_m3"].values), f"observado distinto en {mod}"
        pred[mod] = m.values
    return val, obtenido, pred


def grupos(val):
    g = [("rama (principal)", f"rama > {UMBRAL_RAMA} m", val["rama_m"] > UMBRAL_RAMA),
         ("rama (principal)", f"rama <= {UMBRAL_RAMA} m", val["rama_m"] <= UMBRAL_RAMA),
         ("operadora", "YPF", val["operadora"] == YPF),
         ("operadora", "resto de operadoras", val["operadora"] != YPF)]
    for t in sorted(val["tipo_terminacion"].dropna().unique()):
        g.append(("tipo de terminación", t, val["tipo_terminacion"] == t))
    if val["tipo_terminacion"].isna().any():
        g.append(("tipo de terminación", "(faltante)", val["tipo_terminacion"].isna()))
    g += [("mes imputado", "con mes imputado", val["mes_faltante_imputado"]),
          ("mes imputado", "sin mes imputado", ~val["mes_faltante_imputado"]),
          ("arranque irregular", "con arranque irregular", val["arranque_irregular"]),
          ("arranque irregular", "sin arranque irregular", ~val["arranque_irregular"])]
    return [(a, b, np.asarray(m, bool)) for a, b, m in g]


def bootstrap_grupo(y, pad, Pa, Pb):
    """Diseño §8.3 restringido al grupo: se sortean con reemplazo los PAD del grupo
    (default_rng(2026)); en cada réplica, MAE promedio de las semillas; IC 95 % percentil
    de MAE(a) − MAE(b)."""
    pad_ids, idx = np.unique(pad, return_inverse=True)
    n_pad = np.bincount(idx)
    rng = np.random.default_rng(SEMILLA_BOOT)
    sorteo = rng.integers(0, len(pad_ids), size=(N_BOOT, len(pad_ids)))
    n_rep = n_pad[sorteo].sum(1)

    def mae_rep(P):
        E = np.abs(P - y[:, None])
        S = np.stack([np.bincount(idx, weights=E[:, k], minlength=len(pad_ids))
                      for k in range(E.shape[1])], axis=1)
        return (S[sorteo].sum(1) / n_rep[:, None]).mean(1)

    dif = mae_rep(Pa) - mae_rep(Pb)
    lo, hi = np.percentile(dif, [2.5, 97.5])
    return float(lo), float(hi), float(np.mean(dif < 0))


def main():
    val, sha, pred = leer()
    y_all = val["q12_m3"].values
    pad_all = val["pad"].values

    # Control 1: el bootstrap de todos los pozos reproduce el de la etapa 8 (TabICL (a) vs ref).
    lo, hi, _ = bootstrap_grupo(y_all, pad_all, pred["tabicl (a)"], pred[REF])
    assert abs(lo + 2918.70) < 0.05 and abs(hi - 310.06) < 0.05, (lo, hi)

    filas, detalle = [], []
    for variable, nombre, m in grupos(val):
        y, pad = y_all[m], pad_all[m]
        n, npad = int(m.sum()), int(len(np.unique(pad)))
        maes = {}
        for mod, P in pred.items():
            e = np.abs(P[m] - y[:, None]).mean(0)  # MAE por semilla
            maes[mod] = (float(e.mean()), float(e.std(ddof=1)) if e.size > 1 else 0.0,
                         float((P[m] - y[:, None]).mean()))
        orden = sorted(maes, key=lambda k: maes[k][0])
        for r, mod in enumerate(orden, 1):
            detalle.append({"variable": variable, "grupo": nombre, "n_pozos": n, "n_pad": npad,
                            "modelo": mod, "puesto": r, "mae_m3": round(maes[mod][0], 2),
                            "mae_desvio_semillas_m3": round(maes[mod][1], 2),
                            "sesgo_medio_m3": round(maes[mod][2], 2)})
        mejor = orden[0]
        dif = maes[mejor][0] - maes[REF][0]
        aplica = n >= MIN_N_IC and npad >= MIN_PAD_IC and mejor != REF
        if aplica:
            lo, hi, prop = bootstrap_grupo(y, pad, pred[mejor][m], pred[REF][m])
            motivo = ""
        else:
            lo = hi = prop = np.nan
            motivo = ("el mejor es la propia referencia (a)" if mejor == REF
                      else f"no aplica: {n} pozos y {npad} PAD (mínimo {MIN_N_IC} pozos y {MIN_PAD_IC} PAD)")
        adv = []
        if n < MIN_N_ADVERTENCIA:
            adv.append(f"n < {MIN_N_ADVERTENCIA}: muestra chica, cifra inestable")
        adv.append("mejor de 12 elegido post-hoc en validación 2023: exploración, no evidencia")
        filas.append({
            "variable": variable, "grupo": nombre, "n_pozos": n, "n_pad": npad,
            "modelo_menor_mae": mejor, "mae_mejor_m3": round(maes[mejor][0], 2),
            "mae_mejor_desvio_semillas_m3": round(maes[mejor][1], 2),
            "segundo_modelo": orden[1], "mae_segundo_m3": round(maes[orden[1]][0], 2),
            "mae_referencia_a_m3": round(maes[REF][0], 2),
            "puesto_referencia_a": orden.index(REF) + 1,
            "diferencia_mejor_menos_ref_m3": round(dif, 2),
            "ic95_inf_m3": round(lo, 2) if aplica else np.nan,
            "ic95_sup_m3": round(hi, 2) if aplica else np.nan,
            "ic_contiene_0": (bool(lo <= 0 <= hi) if aplica else np.nan),
            "proporcion_replicas_mejor_gana": round(prop, 3) if aplica else np.nan,
            "bootstrap_nota": motivo,
            "advertencias": " | ".join(adv),
        })

    tab = pd.DataFrame(filas)
    det = pd.DataFrame(detalle)

    # Control 2: los MAE coinciden con 08_validacion_subconjuntos.csv donde el grupo existe.
    sub = pd.read_csv(VAL / "08_validacion_subconjuntos.csv")
    alias = {f"rama > {UMBRAL_RAMA} m": f"rama > {UMBRAL_RAMA} m",
             f"rama <= {UMBRAL_RAMA} m": f"rama <= {UMBRAL_RAMA} m",
             "YPF": "YPF", "resto de operadoras": "resto de operadoras",
             "con mes imputado": "con mes_faltante_imputado",
             "sin mes imputado": "sin mes_faltante_imputado",
             "con arranque irregular": "con arranque_irregular",
             "sin arranque irregular": "sin arranque_irregular"}
    n_ctrl = 0
    for _, r in det.iterrows():
        if r["grupo"] in alias:
            s = sub[(sub["subconjunto"] == alias[r["grupo"]]) & (sub["modelo"] == r["modelo"])]
            assert len(s) == 1 and abs(s["mae_m3"].iloc[0] - r["mae_m3"]) < 0.01, (r["grupo"], r["modelo"])
            assert int(s["n_pozos"].iloc[0]) == r["n_pozos"]
            n_ctrl += 1

    tab.to_csv(OUT / "diagnostico_grupos.csv", index=False)
    det.to_csv(OUT / "diagnostico_grupos_detalle.csv", index=False)
    print(f"[OK] SHA-256 tabla {sha}")
    print(f"[OK] bootstrap global reproduce etapa 8 (TabICL (a) − ref (a))")
    print(f"[OK] {n_ctrl} MAE coinciden con 08_validacion_subconjuntos.csv")
    pd.set_option("display.width", 250, "display.max_columns", 30)
    print(tab.drop(columns=["advertencias"]).to_string(index=False))


if __name__ == "__main__":
    main()
