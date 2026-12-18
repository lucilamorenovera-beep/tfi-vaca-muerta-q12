"""
Router · Etapa 2, paso 2 — Comparar configuraciones (SOLO pliegues internos 2021 y 2022)
TFI Vaca Muerta — Lucila Moreno (código generado con IA, Claude; declaración en
vm/documentacion/08_router_adenda.md, consigna §8).

Lee las predicciones de los 12 candidatos en los pliegues (router_02_pliegues.py) y compara
cuatro configuraciones. Solo usa numpy y pandas: corre en cualquier entorno.

REGLAS (escritas antes de ver los resultados de los pliegues)
Grupos del router: solo rama > 3143 m frente a ≤ 3143 m (umbral fijo del diseño §7).
Criterio de un candidato en un grupo: MAE promedio de los pliegues usados (en cada pliegue, MAE
promedio de las semillas, diseño v2). Empates: el más simple según el orden del diseño §9.
  (a) Referencia global (a): referencia por área (a) para todos los pozos. Línea de base.
  (b) Enrutador por rama: en cada grupo, el candidato de menor criterio en ese grupo.
  (c) Cascada: primer modelo = el de menor criterio con todos los pozos; el grupo donde falla
      más = el de mayor MAE del primer modelo (m³, la métrica del TFI); en ese grupo se usa el
      candidato de menor criterio del grupo (si es el mismo, la cascada es el primer modelo solo).
  (d) Ensamble: los 3 mejores por criterio con todos los pozos, uno por familia (la mejor forma
      de cada familia, para que no se repita el mismo modelo con las dos formas).
      (d1) pesos iguales; (d2) pesos proporcionales al inverso del criterio.
      Con semillas: se promedian las predicciones de los modelos semilla por semilla y después
      se promedian los MAE de las semillas (diseño v2).

Evaluación
- Aparente: la regla se aprende con los dos pliegues y se mide en los mismos dos pliegues. Es
  optimista, porque elige y mide con los mismos pozos (por eso NO decide).
- Cruzada (la que decide): la regla se aprende en un pliegue y se mide en el otro (aprendida en A
  -> medida en 2022; aprendida en B -> medida en 2021); MAE = promedio de los dos pliegues. La
  referencia (a) no aprende nada: sus dos MAE son iguales.
- Bootstrap pareado por PAD (diseño §8.3): 2000 réplicas, semilla 2026, estratificado por
  pliegue (en cada réplica se sortean con reemplazo los PAD de cada pliegue), MAE de la réplica
  = promedio de los dos pliegues. IC 95 % percentil de MAE(config) − MAE(referencia (a)).
  Por grupo, lo mismo con los PAD que tienen pozos del grupo.

Comparación informativa (agregada el 19/11/2026 después de la corrida de prueba del código con
6 candidatos, antes de la corrida oficial con los 12; no participa de la elección):
  (i) Mejor candidato único: el de menor criterio con todos los pozos. Responde si enrutar o
      ensamblar agrega algo frente a usar un solo modelo. No reemplaza la selección de la etapa 8.

Regla de elección (la misma lógica del diseño §9)
- Ganadora por MAE = la de menor MAE cruzado.
- Se elige la configuración más simple (orden: referencia global (a) < enrutador < cascada <
  ensamble d1 < ensamble d2) cuya diferencia con la ganadora NO sea significativa.
- Si la elegida no es la referencia, se declara que «supera de forma clara» solo si su IC frente a
  la referencia (a) queda entero por debajo de 0. La regla que se congela es la aprendida con
  los dos pliegues.

No se usa la validación 2023 ni la prueba 2024-2025.

Uso (desde vm/):  python src/router_02_configuraciones.py            (exige los 12 candidatos)
                  python src/router_02_configuraciones.py --prueba    (con los que haya; NO oficial)
"""
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / "resultados/router"
UMBRAL = 3143
N_BOOT, SEMILLA_BOOT = 2000, 2026
N_SEM = 5
REF = "referencia_por_area (a)"
ORDEN = ["referencia_por_area (a)", "referencia_por_area (b)", "ridge (a)", "ridge (b)",
         "random_forest (a)", "random_forest (b)", "lightgbm (a)", "lightgbm (b)",
         "tabpfn (a)", "tabpfn (b)", "tabicl (a)", "tabicl (b)"]
PREFIJO = {m: m.replace("referencia_por_area", "referencia").replace(" (", "_").replace(")", "")
           for m in ORDEN}
CONFIGS = ["(a) referencia global (a)", "(b) enrutador por rama", "(c) cascada",
           "(d1) ensamble 3 mejores, pesos iguales", "(d2) ensamble 3 mejores, inverso del MAE"]
INFO = "(i) mejor candidato único (informativa)"   # no participa de la elección
GRUPOS = {"todos": None, f"rama > {UMBRAL} m": True, f"rama <= {UMBRAL} m": False}


def familia(m):
    return m.split(" ")[0]


# ---- Lectura ---------------------------------------------------------------------------
def leer(prueba):
    P, base = {}, {}
    for m in ORDEN:
        ruta = OUT / f"router_pliegues_{PREFIJO[m]}.csv"
        if not ruta.exists():
            if prueba:
                continue
            sys.exit(f"Falta {ruta.name}: corré router_02_pliegues.py (los árboles y fundacionales en Colab)")
        d = pd.read_csv(ruta)
        assert d["anio_evaluado"].isin([2021, 2022]).all() and d["anio_primera_produccion"].max() <= 2022
        for pl, dp in d.groupby("pliegue"):
            w = dp.pivot(index="idpozo", columns="semilla", values="prediccion_q12_m3").sort_index()
            if w.shape[1] == 1:
                w = pd.concat([w.iloc[:, 0]] * N_SEM, axis=1)
            assert w.shape[1] == N_SEM and w.notna().all().all(), (m, pl)
            P[(m, pl)] = w.values
            info = dp.drop_duplicates("idpozo").set_index("idpozo").sort_index()
            if pl in base:
                assert (base[pl].index == info.index).all()
                assert np.allclose(base[pl]["observado_q12_m3"], info["observado_q12_m3"])
            else:
                base[pl] = info[["pad", "rama_m", "observado_q12_m3"]]
    modelos = [m for m in ORDEN if (m, "A") in P]
    assert REF in modelos
    return P, base, modelos


# ---- Métricas ----------------------------------------------------------------------------
def mascara(base, pl, g):
    lado = GRUPOS[g]
    if lado is None:
        return np.ones(len(base[pl]), bool)
    return (base[pl]["rama_m"].values > UMBRAL) == lado


def mae(Pm, y, mask):
    return float(np.abs(Pm[mask] - y[mask, None]).mean(0).mean())   # promedio de semillas


def criterio(P, base, m, pliegues, g):
    return float(np.mean([mae(P[(m, pl)], base[pl]["observado_q12_m3"].values, mascara(base, pl, g))
                          for pl in pliegues]))


def mejor(P, base, modelos, pliegues, g, excluir=()):
    vals = {m: criterio(P, base, m, pliegues, g) for m in modelos if m not in excluir}
    return min(vals, key=lambda m: (round(vals[m], 6), ORDEN.index(m))), vals


# ---- Reglas -------------------------------------------------------------------------------
def aprender(cfg, P, base, modelos, pliegues):
    """Devuelve la regla como dict: {'tipo': 'por_grupo', 'largo': m, 'corto': m} o
    {'tipo': 'ensamble', 'pesos': {m: w}}."""
    gl, gc = f"rama > {UMBRAL} m", f"rama <= {UMBRAL} m"
    if cfg.startswith("(a)"):
        return {"tipo": "por_grupo", "largo": REF, "corto": REF}
    if cfg.startswith("(i)"):
        m1, _ = mejor(P, base, modelos, pliegues, "todos")
        return {"tipo": "por_grupo", "largo": m1, "corto": m1}
    if cfg.startswith("(b)"):
        return {"tipo": "por_grupo", "largo": mejor(P, base, modelos, pliegues, gl)[0],
                "corto": mejor(P, base, modelos, pliegues, gc)[0]}
    if cfg.startswith("(c)"):
        m1, _ = mejor(P, base, modelos, pliegues, "todos")
        falla = {g: criterio(P, base, m1, pliegues, g) for g in (gl, gc)}
        g_peor = max(falla, key=falla.get)
        m2, _ = mejor(P, base, modelos, pliegues, g_peor)
        r = {"tipo": "por_grupo", "largo": m1, "corto": m1, "primer_modelo": m1,
             "grupo_donde_falla_mas": g_peor, "mae_primer_modelo_por_grupo": falla}
        r["largo" if g_peor == gl else "corto"] = m2
        return r
    _, vals = mejor(P, base, modelos, pliegues, "todos")
    por_fam = {}
    for m in sorted(vals, key=lambda m: (vals[m], ORDEN.index(m))):
        por_fam.setdefault(familia(m), m)
    top = sorted(por_fam.values(), key=lambda m: (vals[m], ORDEN.index(m)))[:3]
    if cfg.startswith("(d1)"):
        w = {m: 1 / len(top) for m in top}
    else:
        inv = {m: 1 / vals[m] for m in top}
        w = {m: inv[m] / sum(inv.values()) for m in top}
    return {"tipo": "ensamble", "pesos": w, "criterio_miembros": {m: vals[m] for m in top}}


def aplicar(regla, P, base, pl):
    if regla["tipo"] == "por_grupo":
        largo = base[pl]["rama_m"].values > UMBRAL
        return np.where(largo[:, None], P[(regla["largo"], pl)], P[(regla["corto"], pl)])
    return sum(w * P[(m, pl)] for m, w in regla["pesos"].items())


def texto(regla):
    if regla["tipo"] == "ensamble":
        return " + ".join(f"{w:.3f}·{m}" for m, w in regla["pesos"].items())
    if regla["largo"] == regla["corto"]:
        return f"{regla['largo']} para todos los pozos"
    return f"si rama > {UMBRAL} m -> {regla['largo']}; si no -> {regla['corto']}"


# ---- Bootstrap estratificado por pliegue ----------------------------------------------------
class Boot:
    def __init__(self, base, mascaras):
        rng = np.random.default_rng(SEMILLA_BOOT)
        self.e = {}
        for pl in ("A", "B"):
            pad = base[pl]["pad"].values[mascaras[pl]]
            ids, idx = np.unique(pad, return_inverse=True)
            sorteo = rng.integers(0, len(ids), size=(N_BOOT, len(ids)))
            self.e[pl] = (idx, len(ids), sorteo, np.bincount(idx)[sorteo].sum(1))
        self.mascaras = mascaras

    def _rep(self, Q, y, pl):
        idx, n, sorteo, nrep = self.e[pl]
        E = np.abs(Q - y[:, None])
        S = np.stack([np.bincount(idx, weights=E[:, k], minlength=n) for k in range(E.shape[1])], 1)
        return (S[sorteo].sum(1) / nrep[:, None]).mean(1)

    def comparar(self, preds_a, preds_b, base):
        dif = np.zeros(N_BOOT)
        for pl in ("A", "B"):
            mk = self.mascaras[pl]
            y = base[pl]["observado_q12_m3"].values[mk]
            dif += self._rep(preds_a[pl][mk], y, pl) - self._rep(preds_b[pl][mk], y, pl)
        dif /= 2
        lo, hi = np.percentile(dif, [2.5, 97.5])
        return float(lo), float(hi), float(np.mean(dif < 0))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prueba", action="store_true", help="correr con los candidatos disponibles (no oficial)")
    args = ap.parse_args()
    P, base, modelos = leer(args.prueba)
    oficial = len(modelos) == len(ORDEN)
    print(f"[{'OK' if oficial else 'PRUEBA'}] {len(modelos)} candidatos: {modelos}")
    n_pl = {pl: len(base[pl]) for pl in base}
    n_largo = {pl: int((base[pl]["rama_m"] > UMBRAL).sum()) for pl in base}
    print(f"[OK] Pozos evaluados: {n_pl}; con rama > {UMBRAL} m: {n_largo}")

    # 1. Candidatos por pliegue y grupo (insumo de las reglas)
    filas = []
    for m in modelos:
        for g in GRUPOS:
            r = {"modelo": m, "grupo": g}
            for pl in ("A", "B"):
                mk = mascara(base, pl, g)
                r[f"n_{pl}"] = int(mk.sum())
                r[f"mae_pliegue_{pl}_m3"] = mae(P[(m, pl)], base[pl]["observado_q12_m3"].values, mk)
            r["criterio_promedio_m3"] = (r["mae_pliegue_A_m3"] + r["mae_pliegue_B_m3"]) / 2
            filas.append(r)
    cand = pd.DataFrame(filas)
    cand["puesto_en_grupo"] = cand.groupby("grupo")["criterio_promedio_m3"].rank(method="first").astype(int)

    # 2. Reglas: con los dos pliegues (la que se congelaría) y con cada pliegue (evaluación cruzada)
    reglas = {(cfg, k): aprender(cfg, P, base, modelos, pl)
              for cfg in CONFIGS + [INFO] for k, pl in (("AB", ["A", "B"]), ("A", ["A"]), ("B", ["B"]))}

    # 3. Predicciones aparentes y cruzadas
    pred = {}
    for cfg in CONFIGS + [INFO]:
        pred[(cfg, "aparente")] = {pl: aplicar(reglas[(cfg, "AB")], P, base, pl) for pl in ("A", "B")}
        pred[(cfg, "cruzada")] = {"A": aplicar(reglas[(cfg, "B")], P, base, "A"),
                                  "B": aplicar(reglas[(cfg, "A")], P, base, "B")}

    # 4. MAE y bootstrap frente a la referencia (a)
    boots = {g: Boot(base, {pl: mascara(base, pl, g) for pl in ("A", "B")}) for g in GRUPOS}
    ref_pred = {pl: P[(REF, pl)] for pl in ("A", "B")}
    filas_mae, filas_boot = [], []
    for cfg in CONFIGS + [INFO]:
        for ev in ("cruzada", "aparente"):
            for g in GRUPOS:
                r = {"configuracion": cfg, "evaluacion": ev, "grupo": g}
                for pl in ("A", "B"):
                    mk = mascara(base, pl, g)
                    y = base[pl]["observado_q12_m3"].values
                    r[f"n_{pl}"] = int(mk.sum())
                    r[f"mae_pliegue_{pl}_m3"] = mae(pred[(cfg, ev)][pl], y, mk)
                    r[f"ref_mae_pliegue_{pl}_m3"] = mae(ref_pred[pl], y, mk)
                r["mae_promedio_m3"] = (r["mae_pliegue_A_m3"] + r["mae_pliegue_B_m3"]) / 2
                r["ref_mae_promedio_m3"] = (r["ref_mae_pliegue_A_m3"] + r["ref_mae_pliegue_B_m3"]) / 2
                r["diferencia_vs_ref_m3"] = r["mae_promedio_m3"] - r["ref_mae_promedio_m3"]
                filas_mae.append(r)
                if ev == "cruzada" and not cfg.startswith("(a)"):
                    lo, hi, prop = boots[g].comparar(pred[(cfg, ev)], ref_pred, base)
                    filas_boot.append({"configuracion_a": cfg, "configuracion_b": CONFIGS[0],
                                       "evaluacion": ev, "grupo": g,
                                       "diferencia_mae_m3": r["diferencia_vs_ref_m3"],
                                       "ic95_inf_m3": lo, "ic95_sup_m3": hi,
                                       "significativa": bool(hi < 0 or lo > 0),
                                       "supera_claramente": bool(hi < 0),
                                       "proporcion_replicas_a_mejor": prop,
                                       "n_pad_A": boots[g].e["A"][1], "n_pad_B": boots[g].e["B"][1],
                                       "replicas": N_BOOT, "semilla": SEMILLA_BOOT})
    tmae = pd.DataFrame(filas_mae)

    # 5. Elección (diseño §9 trasladado a configuraciones)
    cz = tmae[(tmae["evaluacion"] == "cruzada") & (tmae["grupo"] == "todos")
              & (tmae["configuracion"].isin(CONFIGS))].set_index("configuracion")
    ganadora = cz["mae_promedio_m3"].idxmin()
    for cfg in CONFIGS:
        if cfg == ganadora:
            continue
        lo, hi, prop = boots["todos"].comparar(pred[(cfg, "cruzada")], pred[(ganadora, "cruzada")], base)
        filas_boot.append({"configuracion_a": cfg, "configuracion_b": ganadora, "evaluacion": "cruzada",
                           "grupo": "todos",
                           "diferencia_mae_m3": cz.loc[cfg, "mae_promedio_m3"] - cz.loc[ganadora, "mae_promedio_m3"],
                           "ic95_inf_m3": lo, "ic95_sup_m3": hi, "significativa": bool(hi < 0 or lo > 0),
                           "supera_claramente": bool(hi < 0), "proporcion_replicas_a_mejor": prop,
                           "n_pad_A": boots["todos"].e["A"][1], "n_pad_B": boots["todos"].e["B"][1],
                           "replicas": N_BOOT, "semilla": SEMILLA_BOOT})
    for cfg in CONFIGS[1:]:   # informativo: cada configuración frente al mejor candidato único
        for g in GRUPOS:
            lo, hi, prop = boots[g].comparar(pred[(cfg, "cruzada")], pred[(INFO, "cruzada")], base)
            a = tmae[(tmae.configuracion == cfg) & (tmae.evaluacion == "cruzada") & (tmae.grupo == g)]
            b = tmae[(tmae.configuracion == INFO) & (tmae.evaluacion == "cruzada") & (tmae.grupo == g)]
            filas_boot.append({"configuracion_a": cfg, "configuracion_b": INFO, "evaluacion": "cruzada",
                               "grupo": g,
                               "diferencia_mae_m3": float(a.mae_promedio_m3.iloc[0] - b.mae_promedio_m3.iloc[0]),
                               "ic95_inf_m3": lo, "ic95_sup_m3": hi, "significativa": bool(hi < 0 or lo > 0),
                               "supera_claramente": bool(hi < 0), "proporcion_replicas_a_mejor": prop,
                               "n_pad_A": boots[g].e["A"][1], "n_pad_B": boots[g].e["B"][1],
                               "replicas": N_BOOT, "semilla": SEMILLA_BOOT})
    tboot = pd.DataFrame(filas_boot)
    vs_gan = tboot[(tboot["configuracion_b"] == ganadora) & (tboot["grupo"] == "todos")].set_index("configuracion_a")
    elegida = next(cfg for cfg in CONFIGS
                   if cfg == ganadora or not vs_gan.loc[cfg, "significativa"])
    vs_ref = tboot[(tboot["configuracion_b"] == CONFIGS[0]) & (tboot["grupo"] == "todos")].set_index("configuracion_a")
    supera = bool(elegida != CONFIGS[0] and vs_ref.loc[elegida, "supera_claramente"])

    # 6. Salidas
    reglas_t = pd.DataFrame([{"configuracion": cfg, "aprendida_con": k, "regla": texto(reglas[(cfg, k)]),
                              "detalle": json.dumps(reglas[(cfg, k)], ensure_ascii=False)}
                             for (cfg, k) in reglas])
    filas_p = []
    for (cfg, ev), dd in pred.items():
        for pl in ("A", "B"):
            for k in range(N_SEM):
                filas_p.append(pd.DataFrame({
                    "configuracion": cfg, "evaluacion": ev, "pliegue": pl,
                    "anio_evaluado": 2021 if pl == "A" else 2022, "semilla": k,
                    "idpozo": base[pl].index, "pad": base[pl]["pad"].values,
                    "rama_m": base[pl]["rama_m"].values,
                    "prediccion_q12_m3": dd[pl][:, k],
                    "observado_q12_m3": base[pl]["observado_q12_m3"].values}))
    pref = "router_PRUEBA_" if not oficial else "router_"
    cand.round(3).to_csv(OUT / f"{pref}candidatos_pliegues.csv", index=False)
    reglas_t.to_csv(OUT / f"{pref}configuraciones_reglas.csv", index=False)
    pd.concat(filas_p).round(3).to_csv(OUT / f"{pref}configuraciones_predicciones.csv", index=False)
    tmae.round(3).to_csv(OUT / f"{pref}configuraciones_mae.csv", index=False)
    tboot.round(3).to_csv(OUT / f"{pref}configuraciones_bootstrap.csv", index=False)
    resumen = {"fecha": datetime.now().isoformat(timespec="seconds"), "oficial": oficial,
               "candidatos": modelos, "pozos_por_pliegue": n_pl, "pozos_rama_larga": n_largo,
               "ganadora_por_mae_cruzado": ganadora, "elegida": elegida,
               "regla_congelable": texto(reglas[(elegida, "AB")]),
               "detalle_regla": reglas[(elegida, "AB")],
               "supera_claramente_a_la_referencia": supera,
               "mae_cruzado_m3": cz["mae_promedio_m3"].round(2).to_dict(),
               "bootstrap_vs_referencia": vs_ref[["diferencia_mae_m3", "ic95_inf_m3", "ic95_sup_m3",
                                                  "significativa"]].round(2).to_dict(orient="index"),
               "reglas_por_pliegue": {cfg: {k: texto(reglas[(cfg, k)]) for k in ("AB", "A", "B")}
                                      for cfg in CONFIGS + [INFO]}}
    vs_info = tboot[(tboot["configuracion_b"] == INFO) & (tboot["grupo"] == "todos")].set_index("configuracion_a")
    resumen["informativo_vs_mejor_candidato_unico"] = {
        "regla": texto(reglas[(INFO, "AB")]),
        "mae_cruzado_m3": float(tmae[(tmae.configuracion == INFO) & (tmae.evaluacion == "cruzada")
                                     & (tmae.grupo == "todos")].mae_promedio_m3.iloc[0]),
        "bootstrap": vs_info[["diferencia_mae_m3", "ic95_inf_m3", "ic95_sup_m3", "significativa"]]
                     .round(2).to_dict(orient="index")}
    with open(OUT / f"{pref}02_resumen.json", "w", encoding="utf-8") as f:
        json.dump(resumen, f, ensure_ascii=False, indent=2, default=str)

    pd.set_option("display.width", 220, "display.max_columns", 20, "display.max_colwidth", 90)
    print("\n--- Reglas ---")
    print(reglas_t[["configuracion", "aprendida_con", "regla"]].to_string(index=False))
    print("\n--- MAE (promedio de los pliegues 2021 y 2022) ---")
    print(tmae[["configuracion", "evaluacion", "grupo", "n_A", "n_B", "mae_promedio_m3",
                "ref_mae_promedio_m3", "diferencia_vs_ref_m3"]].round(0).to_string(index=False))
    print("\n--- Bootstrap (cruzada) ---")
    print(tboot[["configuracion_a", "configuracion_b", "grupo", "diferencia_mae_m3", "ic95_inf_m3",
                 "ic95_sup_m3", "significativa", "proporcion_replicas_a_mejor"]].round(1).to_string(index=False))
    print(f"\nGanadora por MAE cruzado: {ganadora}\nElegida: {elegida}\n"
          f"Regla: {texto(reglas[(elegida, 'AB')])}\nSupera claramente a la referencia (a): {supera}")


if __name__ == "__main__":
    main()
