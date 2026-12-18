"""
Router · Etapa 2, paso 3 — Otros grupos de enrutamiento (SOLO pliegues internos 2021 y 2022)
TFI Vaca Muerta — Lucila Moreno (código generado con IA, Claude; declaración en
vm/documentacion/08_router_adenda.md, consigna §8).

No reentrena nada: lee las predicciones ya guardadas de los 12 candidatos en los pliegues
(resultados/router/router_pliegues_*.csv) y reutiliza las funciones de router_02_configuraciones.py
(criterio, evaluación cruzada y bootstrap por PAD estratificado por pliegue).

REGLAS (escritas antes de correr)
- Comparador: el mejor candidato único (configuración (i) de router_02), MAE cruzado 8.765,5 m³.
  No se compara contra la referencia global.
- (e) Enrutador por operadora: YPF frente al resto (`operadora` contiene «YPF»). En cada grupo,
  el candidato de menor criterio (MAE promedio de los pliegues usados; en cada pliegue, promedio
  de las cinco semillas). Empates: el más simple (orden del diseño §9). Es la prueba principal.
- (f) Enrutador por tipo de terminación (EXPLORACIÓN): un candidato por cada tipo, con la misma
  regla. Un tipo con menos de 10 pozos en los pliegues con que se aprende la regla no tiene
  candidato propio y usa el mejor candidato único de esos mismos pliegues; lo mismo para un tipo
  que no aparezca. «Camisas y punzados» tiene 6 pozos por pliegue: cae siempre en ese caso.
- Evaluación cruzada (la que decide): regla aprendida en A -> medida en 2022; aprendida en B ->
  medida en 2021; MAE = promedio de los dos pliegues.
- Bootstrap pareado por PAD: 2000 réplicas, semilla 2026, estratificado por pliegue. IC 95 %
  percentil de MAE(enrutador) − MAE(mejor candidato único). Significativo si no contiene el 0;
  «supera» solo si el IC queda entero por debajo de 0.
- Decisión: si ningún enrutador supera al mejor candidato único, no hay router útil y se congela
  el mejor candidato único aprendido con los dos pliegues.
- No se usa la validación 2023 ni la prueba 2024-2025 (la tabla se lee solo para el tipo de
  terminación, con la huella verificada y los Q12 de prueba borrados).

Uso (desde vm/):  python src/router_03_grupos.py
"""
import hashlib
import importlib.util
import json
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("r2", BASE / "src/router_02_configuraciones.py")
r2 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(r2)

OUT = r2.OUT
HUELLA_TABLA = "ea6b1ec62c65bf8ab7a665bfe48e742d2ecf6482027de26c733e667b5584355f"
MIN_POZOS = 10
COMPARADOR = "(i) mejor candidato único"
CONFIGS = {"(e) enrutador por operadora (YPF / resto)": "grupo_operadora",
           "(f) enrutador por tipo de terminación (exploración)": "grupo_terminacion"}


def leer():
    P, base, modelos = r2.leer(prueba=False)
    ruta = BASE / "datos/procesados/tabla_pozos.csv"
    assert hashlib.sha256(ruta.read_bytes()).hexdigest() == HUELLA_TABLA, "huella de la tabla"
    t = pd.read_csv(ruta)
    t.loc[t.particion == "prueba", ["q12_m3", "q12_por_m"]] = np.nan
    t = t.set_index("idpozo")
    op = {}
    for f in OUT.glob("router_pliegues_referencia_a.csv"):
        d = pd.read_csv(f).drop_duplicates(["pliegue", "idpozo"])
        op = {(r.pliegue, r.idpozo): r.operadora for r in d.itertuples()}
    for pl in ("A", "B"):
        b = base[pl].copy()
        assert t.loc[b.index, "anio_primera_produccion"].max() <= 2022
        b["grupo_operadora"] = ["YPF" if "YPF" in op[(pl, i)].upper() else "resto" for i in b.index]
        b["grupo_terminacion"] = t.loc[b.index, "tipo_terminacion"].values
        base[pl] = b
    return P, base, modelos


def mae_mask(Pm, y, mask):
    return float(np.abs(Pm[mask] - y[mask, None]).mean(0).mean()) if mask.any() else np.nan


def criterio(P, base, m, pliegues, var=None, g=None):
    vals = []
    for pl in pliegues:
        y = base[pl]["observado_q12_m3"].values
        mk = np.ones(len(y), bool) if var is None else (base[pl][var].values == g)
        vals.append(mae_mask(P[(m, pl)], y, mk))
    return float(np.nanmean(vals))


def mejor(P, base, modelos, pliegues, var=None, g=None):
    v = {m: criterio(P, base, m, pliegues, var, g) for m in modelos}
    return min(v, key=lambda m: (round(v[m], 6), r2.ORDEN.index(m))), v


def aprender(var, P, base, modelos, pliegues):
    defecto, _ = mejor(P, base, modelos, pliegues)
    if var is None:
        return {"var": None, "asignacion": {}, "defecto": defecto, "n": {}}
    grupos = sorted(set().union(*[set(base[pl][var]) for pl in pliegues]))
    asig, n = {}, {}
    for g in grupos:
        n[g] = int(sum((base[pl][var].values == g).sum() for pl in pliegues))
        if n[g] >= MIN_POZOS:
            asig[g] = mejor(P, base, modelos, pliegues, var, g)[0]
    return {"var": var, "asignacion": asig, "defecto": defecto, "n": n}


def aplicar(regla, P, base, pl):
    out = P[(regla["defecto"], pl)].copy()
    if regla["var"] is None:
        return out
    gs = base[pl][regla["var"]].values
    for g, m in regla["asignacion"].items():
        out[gs == g] = P[(m, pl)][gs == g]
    return out


def texto(regla):
    if not regla["asignacion"] or set(regla["asignacion"].values()) == {regla["defecto"]}:
        return f"{regla['defecto']} para todos los pozos"
    partes = [f"{g} -> {m}" for g, m in regla["asignacion"].items()]
    return "; ".join(partes) + f"; otros grupos (chicos o no vistos) -> {regla['defecto']}"


def main():
    P, base, modelos = leer()
    print(f"[OK] {len(modelos)} candidatos; pozos {{A: {len(base['A'])}, B: {len(base['B'])}}}")
    todas = {COMPARADOR: None, **CONFIGS}
    reglas = {(c, k): aprender(v, P, base, modelos, pls)
              for c, v in todas.items() for k, pls in (("AB", ["A", "B"]), ("A", ["A"]), ("B", ["B"]))}
    pred = {c: {"A": aplicar(reglas[(c, "B")], P, base, "A"),
                "B": aplicar(reglas[(c, "A")], P, base, "B")} for c in todas}

    # subgrupos donde se informa el MAE
    subgrupos = {"todos": (None, None)}
    for g in ("YPF", "resto"):
        subgrupos[f"operadora: {g}"] = ("grupo_operadora", g)
    for g in sorted(set(base["A"]["grupo_terminacion"]) | set(base["B"]["grupo_terminacion"])):
        subgrupos[f"terminación: {g}"] = ("grupo_terminacion", g)

    def mascaras(var, g):
        return {pl: (np.ones(len(base[pl]), bool) if var is None else base[pl][var].values == g)
                for pl in ("A", "B")}

    filas_mae, filas_boot = [], []
    for c in todas:
        for sg, (var, g) in subgrupos.items():
            mk = mascaras(var, g)
            r = {"configuracion": c, "evaluacion": "cruzada", "subgrupo": sg}
            for pl in ("A", "B"):
                y = base[pl]["observado_q12_m3"].values
                r[f"n_{pl}"] = int(mk[pl].sum())
                r[f"mae_pliegue_{pl}_m3"] = mae_mask(pred[c][pl], y, mk[pl])
                r[f"comparador_mae_pliegue_{pl}_m3"] = mae_mask(pred[COMPARADOR][pl], y, mk[pl])
            r["mae_promedio_m3"] = (r["mae_pliegue_A_m3"] + r["mae_pliegue_B_m3"]) / 2
            r["comparador_mae_promedio_m3"] = (r["comparador_mae_pliegue_A_m3"] + r["comparador_mae_pliegue_B_m3"]) / 2
            r["diferencia_vs_comparador_m3"] = r["mae_promedio_m3"] - r["comparador_mae_promedio_m3"]
            r["advertencia"] = ("grupo chico (< 30 pozos en algún pliegue): cifra inestable"
                                if min(r["n_A"], r["n_B"]) < 30 else "")
            filas_mae.append(r)
            if c != COMPARADOR:
                b = r2.Boot(base, mk)
                lo, hi, prop = b.comparar(pred[c], pred[COMPARADOR], base)
                filas_boot.append({"configuracion_a": c, "configuracion_b": COMPARADOR, "evaluacion": "cruzada",
                                   "subgrupo": sg, "diferencia_mae_m3": r["diferencia_vs_comparador_m3"],
                                   "ic95_inf_m3": lo, "ic95_sup_m3": hi,
                                   "significativa": bool(hi < 0 or lo > 0), "supera": bool(hi < 0),
                                   "proporcion_replicas_a_mejor": prop,
                                   "n_pad_A": b.e["A"][1], "n_pad_B": b.e["B"][1],
                                   "replicas": r2.N_BOOT, "semilla": r2.SEMILLA_BOOT,
                                   "advertencia": r["advertencia"]})
    tmae, tboot = pd.DataFrame(filas_mae), pd.DataFrame(filas_boot)
    comp = tmae[(tmae.configuracion == COMPARADOR) & (tmae.subgrupo == "todos")].mae_promedio_m3.iloc[0]
    assert abs(comp - 8765.478) < 0.01, f"el comparador no reproduce router_02 ({comp})"

    principal = tboot[tboot.subgrupo == "todos"].set_index("configuracion_a")
    alguno = bool(principal["supera"].any())
    congelada = reglas[(COMPARADOR, "AB")]
    reglas_t = pd.DataFrame([{"configuracion": c, "aprendida_con": k, "regla": texto(reglas[(c, k)]),
                              "detalle": json.dumps(reglas[(c, k)], ensure_ascii=False)}
                             for (c, k) in reglas])
    tmae.round(3).to_csv(OUT / "router_03_grupos_mae.csv", index=False)
    tboot.round(3).to_csv(OUT / "router_03_grupos_bootstrap.csv", index=False)
    reglas_t.to_csv(OUT / "router_03_grupos_reglas.csv", index=False)
    resumen = {
        "fecha": datetime.now().isoformat(timespec="seconds"),
        "datos": "solo pliegues internos 2021 (A) y 2022 (B); sin validación 2023 ni prueba 2024-2025",
        "comparador": {"configuracion": COMPARADOR, "mae_cruzado_m3": round(float(comp), 2),
                       "regla_con_los_dos_pliegues": texto(congelada)},
        "configuraciones_probadas": {
            "router_02 (rama)": ["(a) referencia global (a)", "(b) enrutador por rama", "(c) cascada",
                                 "(d1) ensamble 3 mejores, pesos iguales",
                                 "(d2) ensamble 3 mejores, inverso del MAE"],
            "router_03 (este script)": list(CONFIGS),
            "total_configuraciones_de_router": 7,
            "comparador_informativo_no_cuenta": COMPARADOR},
        "resultado_principal": principal[["diferencia_mae_m3", "ic95_inf_m3", "ic95_sup_m3", "significativa",
                                          "supera", "proporcion_replicas_a_mejor"]].round(2).to_dict(orient="index"),
        "mae_cruzado_m3": tmae[tmae.subgrupo == "todos"].set_index("configuracion").mae_promedio_m3.round(2).to_dict(),
        "reglas": {c: {k: texto(reglas[(c, k)]) for k in ("AB", "A", "B")} for c in todas},
        "algun_router_supera_al_mejor_unico": alguno,
        "decision": ("hay router útil: revisar" if alguno else
                     f"no hay router útil; se congela el mejor candidato único: {texto(congelada)}"),
        "modelo_congelado": congelada["defecto"] if not alguno else None,
    }
    with open(OUT / "router_03_resumen.json", "w", encoding="utf-8") as f:
        json.dump(resumen, f, ensure_ascii=False, indent=2)

    pd.set_option("display.width", 220, "display.max_columns", 20, "display.max_colwidth", 110)
    print("\n--- Reglas ---"); print(reglas_t[["configuracion", "aprendida_con", "regla"]].to_string(index=False))
    print("\n--- MAE cruzado ---")
    print(tmae[["configuracion", "subgrupo", "n_A", "n_B", "mae_promedio_m3", "comparador_mae_promedio_m3",
                "diferencia_vs_comparador_m3", "advertencia"]].round(1).to_string(index=False))
    print("\n--- Bootstrap frente al mejor candidato único ---")
    print(tboot[["configuracion_a", "subgrupo", "diferencia_mae_m3", "ic95_inf_m3", "ic95_sup_m3",
                 "significativa", "supera", "proporcion_replicas_a_mejor"]].round(1).to_string(index=False))
    print("\n" + resumen["decision"])


if __name__ == "__main__":
    main()
