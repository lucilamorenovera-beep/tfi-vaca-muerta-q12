"""
Etapa 8 — Selección del modelo final con la regla del diseño congelado (§9)
TFI Vaca Muerta — Lucila Moreno (código generado con IA, Claude; ver declaración en 08_seleccion.md)

No entrena nada. Lee las predicciones de validación 2023 de los ocho candidatos:

  referencia (a) referencia.csv (etapa 5)     referencia (b) referencia_b.csv (etapa 8)
  Ridge (a)      ridge.csv (etapa 6)          Ridge (b)      ridge_b.csv (etapa 8)
  RF (a)         random_forest.csv (etapa 7)  RF (b)         random_forest_b.csv (etapa 8, Colab)
  LightGBM (a)   lightgbm.csv (etapa 7)       LightGBM (b)   lightgbm_b.csv (etapa 8, Colab)

más los cuatro de la adenda 03 (tabpfn_a.csv, tabpfn_b.csv, tabicl_a.csv, tabicl_b.csv, Colab),
y aplica la regla del §9, sin excepciones:
  1. ganador = menor MAE en validación 2023 (promedio de las cinco semillas en los árboles);
  2. orden de simplicidad: ref (a) < ref (b) < Ridge (a) < Ridge (b) < RF (a) < RF (b) < LGBM (a) < LGBM (b)
     < TabPFN (a) < TabPFN (b) < TabICL (a) < TabICL (b)  (los cuatro últimos, adenda 03);
  3. se recorren los más simples que el ganador, del más simple al más complejo, y se elige el
     primero cuya diferencia de MAE con el ganador NO sea significativa (bootstrap por PAD, §8.3);
     si ninguno cumple, queda el ganador.
Informa además qué habría elegido la regla con los ocho candidatos originales (adenda 03, §5).

Además informa P2 (forma b frente a forma a, en todos los pozos y en ramas > 3143 m), el error
por operadora (YPF frente al resto), los gráficos y la configuración final para la etapa 9
(vm/config/08_modelo_final.json). No usa filas de prueba: se descartan al leer la tabla.

Uso:  python src/08_seleccion.py     (desde vm/, después de los tres scripts de la forma b)
"""
import hashlib
import importlib.util
import json
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

_spec = importlib.util.spec_from_file_location("comun8", Path(__file__).with_name("08_comun.py"))
c = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(c)
plt, OUT = c.plt, c.OUT
CONFIG = c.c7.BASE / "config"
CONFIG.mkdir(parents=True, exist_ok=True)
FIG_DEF = c.c7.BASE / "informe/figuras"

train, val, sha = c.leer_datos()
y = val["q12_m3"].values

# ---- 1. Predicciones de los ocho candidatos ----------------------------------------------
PRED, faltan = {}, []
for nombre in c.ORDEN:
    P = c.leer_predicciones(nombre, val)
    if P is None:
        faltan.append(nombre)
    else:
        PRED[nombre] = P
if faltan:
    print(f"[AVISO] Faltan {faltan}: la selección NO es definitiva hasta tener todos los candidatos")
candidatos = [m for m in c.ORDEN if m in PRED]
assert np.allclose(PRED[c.REF][:, 0], val["pred_referencia"]) and np.allclose(PRED[c.RIDGE][:, 0], val["pred_ridge"])


def leer_json(nombre):
    r = OUT / nombre
    return json.loads(r.read_text(encoding="utf-8")) if r.exists() else {}


J = {"rf_a": leer_json("random_forest_resumen.json"), "lgb_a": leer_json("lightgbm_resumen.json"),
     "rf_b": leer_json("random_forest_b_resumen.json"), "lgb_b": leer_json("lightgbm_b_resumen.json"),
     "rr_b": leer_json("referencia_ridge_b_resumen.json"),
     "tp_a": leer_json("tabpfn_a_resumen.json"), "tp_b": leer_json("tabpfn_b_resumen.json"),
     "ti_a": leer_json("tabicl_a_resumen.json"), "ti_b": leer_json("tabicl_b_resumen.json")}
HIPER = {"referencia_por_area (a)": {}, "referencia_por_area (b)": {},
         "ridge (a)": {"alpha": c.c7.ALPHA_RIDGE},
         "ridge (b)": {"alpha": J["rr_b"].get("ridge_b", {}).get("alpha_elegido")},
         "random_forest (a)": J["rf_a"].get("hiperparametros_elegidos"),
         "random_forest (b)": J["rf_b"].get("hiperparametros_elegidos"),
         "lightgbm (a)": J["lgb_a"].get("hiperparametros_elegidos"),
         "lightgbm (b)": J["lgb_b"].get("hiperparametros_elegidos"),
         "tabpfn (a)": {"pesos": "v2", "hiperparametros": "por defecto"},
         "tabpfn (b)": {"pesos": "v2", "hiperparametros": "por defecto"},
         "tabicl (a)": {"hiperparametros": "por defecto"}, "tabicl (b)": {"hiperparametros": "por defecto"}}

# ---- 2. Tabla de los ocho candidatos -------------------------------------------------------
filas = []
for mod in candidatos:
    P = PRED[mod]
    ms = pd.DataFrame([c.metricas(y, P[:, k]) for k in range(P.shape[1])])
    prom = ms.mean().to_dict(); prom["n_pozos"] = int(prom["n_pozos"])
    filas.append({"orden_simplicidad": c.ORDEN.index(mod) + 1, "modelo": mod,
                  "hiperparametros": ", ".join(f"{k}={v}" for k, v in (HIPER[mod] or {}).items()),
                  "semillas": "0–4 (promedio)" if P.shape[1] > 1 else "—", **prom,
                  "mae_desvio_semillas_m3": float(ms["mae_m3"].std(ddof=1)) if P.shape[1] > 1 else 0.0})
tabla = pd.DataFrame(filas)
tabla.round(4).to_csv(OUT / "08_validacion_candidatos.csv", index=False)
print("\n--- Validación 2023: los candidatos (orden de simplicidad) ---")
print(tabla.drop(columns=["hiperparametros"]).round(3).to_string(index=False))

# ---- 3. Regla de selección (§9) --------------------------------------------------------------
bs = c.Bootstrap(val)
c.verificar_bootstrap_etapa6(bs, val)
mae = tabla.set_index("modelo")["mae_m3"]


def aplicar_regla(lista):
    """§9: ganador por MAE dentro de `lista`; después, el más simple no significativamente peor."""
    gan = mae.loc[[m for m in lista if m in PRED]].idxmin()
    pasos, eleg = [], gan
    for cand in c.ORDEN[:c.ORDEN.index(gan)]:
        if cand not in PRED or cand not in lista:
            continue
        r = bs.comparar(cand, PRED[cand], gan, PRED[gan])
        r["paso"] = len(pasos) + 1
        r["resultado"] = ("significativa: se descarta y se sigue" if r["significativa"]
                          else "no significativa: SE ELIGE")
        pasos.append(r)
        if not r["significativa"]:
            eleg = cand
            break
    return gan, eleg, pd.DataFrame(pasos)


ganador, elegido, regla = aplicar_regla(c.ORDEN)
regla.round(2).to_csv(OUT / "08_regla_seleccion.csv", index=False)
ganador_8, elegido_8, regla_8 = aplicar_regla(c.ORDEN_ORIGINAL)
regla_8.round(2).to_csv(OUT / "08_regla_seleccion_ocho_originales.csv", index=False)
print(f"\n--- Regla de selección ---\n[1] Ganador por MAE: {ganador} ({mae[ganador]:.2f} m³)")
if len(regla):
    print(regla[["paso", "modelo_a", "modelo_b", "diferencia_mae_m3", "ic95_inf_m3", "ic95_sup_m3",
                 "resultado"]].round(1).to_string(index=False))
print(f"[OK] ELEGIDO: {elegido}" + ("" if not faltan else "  (provisorio: faltan candidatos)"))
print(f"[OK] Con los ocho candidatos originales (sin la adenda 03): ganador {ganador_8}, elegido {elegido_8}")

# ---- 4. Todos frente a la referencia (a), y semillas significativas ---------------------------
Pref = PRED[c.REF]
vs_ref = []
for mod in candidatos[1:]:
    r = bs.comparar(mod, PRED[mod], c.REF, Pref)
    if PRED[mod].shape[1] > 1:
        r["semillas_significativas"] = int(sum(
            bs.comparar(mod, PRED[mod][:, [k]], c.REF, Pref)["significativa"] for k in range(PRED[mod].shape[1])))
    vs_ref.append(r)
vs_ref = pd.DataFrame(vs_ref)
vs_ref.round(2).to_csv(OUT / "08_bootstrap_vs_referencia.csv", index=False)
print("\n--- Cada candidato frente a la referencia (a) ---")
print(vs_ref[["modelo_a", "diferencia_mae_m3", "ic95_inf_m3", "ic95_sup_m3", "significativa"]]
      .round(1).to_string(index=False))

# ---- 5. P2: forma (b) frente a forma (a), en todos y en ramas largas ---------------------------
larga = (val["rama_m"] > c.UMBRAL_RAMA_LARGA).values
bs_l = c.Bootstrap(val[larga].reset_index(drop=True))
p2 = []
BASES = ["referencia_por_area", "ridge", "random_forest", "lightgbm", "tabpfn", "tabicl"]
for base in BASES:
    a, b = f"{base} (a)", f"{base} (b)"
    if a in PRED and b in PRED:
        for sub, B, m in [("todos", bs, slice(None)), (f"rama > {c.UMBRAL_RAMA_LARGA} m", bs_l, larga)]:
            r = B.comparar(b, PRED[b][m], a, PRED[a][m])
            r["subconjunto"] = sub
            r["n_pozos"] = int(len(y[m]))
            r["mae_a_m3"] = float(np.abs(PRED[a][m] - y[m, None]).mean(0).mean())
            r["mae_b_m3"] = float(np.abs(PRED[b][m] - y[m, None]).mean(0).mean())
            p2.append(r)
p2 = pd.DataFrame(p2)
p2.round(2).to_csv(OUT / "08_p2_forma_b_vs_a.csv", index=False)
print("\n--- P2: MAE(b) − MAE(a) ---")
print(p2[["subconjunto", "modelo_a", "n_pozos", "mae_a_m3", "mae_b_m3", "diferencia_mae_m3",
          "ic95_inf_m3", "ic95_sup_m3", "significativa"]].round(1).to_string(index=False))

# ---- 6. Subconjuntos (rama, operadora, banderas) -----------------------------------------------
sub = c.tabla_subconjuntos(val, PRED)
sub.round(4).to_csv(OUT / "08_validacion_subconjuntos.csv", index=False)
oper = sub[sub["subconjunto"].isin(["YPF", "resto de operadoras"])] \
    .pivot(index="modelo", columns="subconjunto", values="mae_m3").loc[candidatos]
print("\n--- MAE por operadora ---")
print(oper.round(1).to_string())

# ---- 7. Gráficos -----------------------------------------------------------------------------
CORTA = {"referencia_por_area": "Ref.", "ridge": "Ridge", "random_forest": "RF", "lightgbm": "LGBM",
         "tabpfn": "TabPFN", "tabicl": "TabICL"}


def corta(mod):
    return f"{CORTA[mod.split(' ')[0]]}\n{mod[-3:]}"


def barra(ax, i, mod, valor):
    ax.bar(i, valor, color=c.color(mod), width=0.62, hatch="///" if c.es_b(mod) else None,
           edgecolor="white" if c.es_b(mod) else c.color(mod), linewidth=0)


# 7a. Los ocho candidatos y la diferencia con la referencia (a)
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.8), gridspec_kw={"width_ratios": [1.4, 1]})
for i, mod in enumerate(candidatos):
    maes = np.abs(PRED[mod] - y[:, None]).mean(0) / 1000
    barra(ax1, i, mod, maes.mean())
    if len(maes) > 1:
        ax1.scatter(np.full(len(maes), i) + np.linspace(-0.15, 0.15, len(maes)), maes, s=10,
                    color=c.TINTA, zorder=3)
    ax1.text(i, maes.mean() + 0.2, f"{maes.mean():.1f}", ha="center", fontsize=8, color=c.TINTA,
             fontweight="bold" if mod == elegido else "normal")
ax1.set_xticks(range(len(candidatos)))
ax1.set_xticklabels([corta(m) for m in candidatos], fontsize=7.5)
ax1.set_ylim(0, mae.max() / 1000 * 1.15)
ax1.set_ylabel("MAE validación 2023 (miles de m³)")
ax1.set_title(f"MAE de los candidatos (rayado = forma b; puntos = semillas)\n"
              f"ganador por MAE: {c.ETIQ[ganador]} · elegido por la regla: {c.ETIQ[elegido]}",
              loc="left", fontsize=9.5, color=c.TINTA); c.estilo(ax1)
for i, r in vs_ref.reset_index(drop=True).iterrows():
    ax2.errorbar(r["diferencia_mae_m3"] / 1000, i,
                 xerr=[[(r["diferencia_mae_m3"] - r["ic95_inf_m3"]) / 1000],
                       [(r["ic95_sup_m3"] - r["diferencia_mae_m3"]) / 1000]],
                 fmt="s" if c.es_b(r["modelo_a"]) else "o", color=c.color(r["modelo_a"]),
                 capsize=3, lw=1.4)
ax2.axvline(0, color=c.GRIS, lw=1, ls="--")
ax2.set_yticks(range(len(vs_ref))); ax2.set_yticklabels([c.ETIQ[m] for m in vs_ref["modelo_a"]], fontsize=8)
ax2.set_ylim(len(vs_ref) - 0.5, -0.5)
ax2.set_xlabel("MAE(candidato) − MAE(referencia (a)), miles de m³\n(IC 95 %, bootstrap por PAD)")
ax2.set_title("Diferencia con la referencia (a)\n(a la izquierda del 0 = mejor)", loc="left",
              fontsize=9.5, color=c.TINTA); c.estilo(ax2)
fig.tight_layout(); fig.savefig(OUT / "08_candidatos.png", dpi=160); plt.close(fig)

# 7b. P2: MAE (a) y (b) en todos los pozos y en ramas largas
if len(p2):
    fig, axs = plt.subplots(1, 2, figsize=(12, 3.9), sharey=False)
    for ax, sname in zip(axs, ["todos", f"rama > {c.UMBRAL_RAMA_LARGA} m"]):
        d = p2[p2["subconjunto"] == sname].reset_index(drop=True)
        for i, r in d.iterrows():
            base = r["modelo_b"]
            ax.bar(i - 0.18, r["mae_a_m3"] / 1000, width=0.34, color=c.color(base))
            ax.bar(i + 0.18, r["mae_b_m3"] / 1000, width=0.34, color=c.color(base), hatch="///",
                   edgecolor="white", linewidth=0)
            ax.text(i - 0.18, r["mae_a_m3"] / 1000 + 0.2, f"{r['mae_a_m3']/1000:.1f}", ha="center", fontsize=7.5)
            ax.text(i + 0.18, r["mae_b_m3"] / 1000 + 0.2,
                    f"{r['mae_b_m3']/1000:.1f}{'*' if r['significativa'] else ''}", ha="center", fontsize=7.5)
        ax.set_xticks(range(len(d)))
        ax.set_xticklabels([c.ETIQ[m].replace(" (a)", "") for m in d["modelo_b"]], fontsize=8)
        ax.set_ylabel("MAE (miles de m³)")
        ax.set_title(f"{'Todos los pozos' if sname == 'todos' else 'Ramas > 3143 m'} "
                     f"(n = {int(d['n_pozos'].iat[0])}) · liso = (a), rayado = (b)\n"
                     f"* = (b) distinta de (a) según el bootstrap por PAD", loc="left", fontsize=9, color=c.TINTA)
        c.estilo(ax)
    fig.tight_layout(); fig.savefig(OUT / "08_p2_forma_b_vs_a.png", dpi=160); plt.close(fig)

# 7c. MAE por operadora
fig, ax = plt.subplots(figsize=(11, 3.8))
xs = np.arange(len(candidatos))
for i, mod in enumerate(candidatos):
    ax.bar(i - 0.2, oper.loc[mod, "YPF"] / 1000, width=0.38, color=c.color(mod), alpha=1.0,
           hatch="///" if c.es_b(mod) else None, edgecolor="white", linewidth=0)
    ax.bar(i + 0.2, oper.loc[mod, "resto de operadoras"] / 1000, width=0.38, color=c.color(mod),
           alpha=0.45, hatch="///" if c.es_b(mod) else None, edgecolor="white", linewidth=0)
ax.set_xticks(xs); ax.set_xticklabels([corta(m) for m in candidatos], fontsize=8)
ax.set_ylabel("MAE validación 2023 (miles de m³)")
n_ypf = int((val["operadora"] == c.OPERADORA_YPF).sum())
ax.set_title(f"MAE por operadora: barra oscura = YPF (n = {n_ypf}), barra clara = resto "
             f"(n = {len(val) - n_ypf})", loc="left", fontsize=9.5, color=c.TINTA); c.estilo(ax)
fig.tight_layout(); fig.savefig(OUT / "08_mae_por_operadora.png", dpi=160); plt.close(fig)

# 7d. Curvas de rama, forma (a) frente a (b) (figura de defensa F14)
curvas = None
for archivo in ["random_forest_curva_rama.csv", "lightgbm_curva_rama.csv", "referencia_ridge_b_curva_rama.csv",
                "random_forest_b_curva_rama.csv", "lightgbm_b_curva_rama.csv", "tabpfn_a_curva_rama.csv",
                "tabpfn_b_curva_rama.csv", "tabicl_a_curva_rama.csv", "tabicl_b_curva_rama.csv"]:
    r = OUT / archivo
    if r.exists():
        d = pd.read_csv(r)
        curvas = d if curvas is None else curvas.merge(d[[col for col in d.columns
                                                          if col == "rama_m" or col not in curvas.columns]], on="rama_m")
rama_max = float(train["rama_m"].max())
if curvas is not None:
    bases = [b for b in BASES if f"{b} (a)" in curvas.columns or f"{b} (b)" in curvas.columns]
    fig, axs = plt.subplots(1, len(bases), figsize=(3.15 * len(bases), 3.6), sharey=True)
    for ax, base in zip(axs, bases):
        ax.axvspan(rama_max, curvas["rama_m"].max(), color="#f1f0eb", zorder=0)
        ax.axvline(rama_max, color=c.GRIS, lw=0.9, ls="--")
        for forma, ls in [("a", "-"), ("b", "--")]:
            col = f"{base} ({forma})"
            if col in curvas.columns:
                ax.plot(curvas["rama_m"], curvas[col] / 1000, color=c.color(col), lw=1.8, ls=ls,
                        label=f"forma ({forma})")
        ax.set_title(c.ETIQ[f"{base} (a)"].replace(" (a)", ""), loc="left", fontsize=9.5, color=c.TINTA)
        ax.set_xlabel("Rama (m)"); c.estilo(ax); ax.legend(frameon=False, fontsize=8, loc="upper left")
    axs[0].set_ylabel("Q12 predicho, pozo típico (miles de m³)")
    fig.suptitle(f"Forma (a) = Q12 directo; forma (b) = Q12 por metro × rama. Zona gris: ramas más largas que "
                 f"todas las de entrenamiento (> {rama_max:.0f} m)", x=0.01, ha="left", fontsize=9.5, color=c.TINTA)
    fig.tight_layout(); fig.savefig(OUT / "08_curva_rama_formas.png", dpi=160)
    if FIG_DEF.exists():
        fig.savefig(FIG_DEF / "F14_forma_por_metro.png", dpi=200)
        fig.savefig(FIG_DEF / "F14_forma_por_metro.svg")
    plt.close(fig)
    curvas.round(1).to_csv(OUT / "08_curva_rama_formas.csv", index=False)

# ---- 8. Configuración final y resumen -----------------------------------------------------------
fila_el = tabla.set_index("modelo").loc[elegido]
base_el, forma_el = elegido.split(" ")[0], elegido[-2]
# Modelo secundario para la etapa 9: decisión con el tutor del 19/11/2026 (adenda del router).
MODELO_SECUNDARIO = "tabpfn (a)"

config = {
    "fecha": datetime.now().isoformat(timespec="seconds"),
    "definitiva": not faltan,
    "modelo_elegido": elegido, "modelo": base_el, "forma_objetivo": forma_el,
    "objetivo": "log(Q12)" if forma_el == "a" else "log(Q12 / rama_m); Q12 = exp(pred) × rama_m",
    "hiperparametros": HIPER[elegido] or {},
    "semillas": c.SEMILLAS if base_el in ("random_forest", "lightgbm") else None,
    "ganador_por_mae": ganador,
    "con_los_ocho_originales": {"ganador_por_mae": ganador_8, "elegido": elegido_8},
    "mae_validacion_2023_m3": float(fila_el["mae_m3"]),
    "entradas": {"numericas": c.NUMERICAS, "categoricas": c.CATEGORICAS},
    "pipeline": {"otras_menos_de_pozos": c.c7.MIN_POZOS_CATEGORIA, "imputacion": "mediana",
                 "standard_scaler": base_el == "ridge", "onehot": "handle_unknown=ignore",
                 "excluir_del_ajuste": c.c7.EXCLUIR_DEL_AJUSTE,
                 "respaldo_referencia_menos_de_pozos": c.MIN_POZOS_RESPALDO},
    "candidatos_para_informar_en_prueba": {m: HIPER[m] or {} for m in candidatos},
    "prueba_etapa_9": {"entrenamiento": "2016-2023 (entrenamiento + validación)",
                       "evaluacion": "2024-2025, una sola vez",
                       # Corrección del 20/11/2026: con el elegido igual a la referencia, la fórmula anterior
                       # «MAE(elegido) − MAE(referencia (a))» daba 0 por construcción. P1 compara cada
                       # candidato con la referencia. El secundario es la decisión con el tutor del 19/11/2026.
                       "modelo_principal": elegido,
                       "modelo_secundario": MODELO_SECUNDARIO,
                       "resultado_principal": ("MAE(candidato) − MAE(referencia_por_area (a)) para cada candidato de "
                                               "candidatos_para_informar_en_prueba, bootstrap por PAD; el principal "
                                               f"({elegido.replace('referencia_por_area', 'referencia')}) se informa con su MAE y el secundario "
                                               f"({MODELO_SECUNDARIO}) se destaca. Ninguna diferencia cambia la elección."),
                       "metricas": ["mae_m3", "mediana_error_absoluto_m3", "mediana_error_relativo",
                                    "sesgo_medio_m3", "r2"],
                       "subconjuntos": ["2024", "2025", f"rama > {c.UMBRAL_RAMA_LARGA} m", "YPF",
                                        "resto de operadoras", "arranque_irregular", "mes_faltante_imputado"],
                       "bootstrap": {"replicas": c.c7.N_BOOT, "semilla": c.c7.SEMILLA_BOOT, "pad": "enlace simple < 50 m"},
                       "comando": "python src/09_prueba.py --config config/08_modelo_final.json",
                       "nota": "09_prueba.py se escribe en la etapa 9 y solo lee esta configuración: no elige nada."},
    "sha256_tabla": sha,
}
ruta_cfg = CONFIG / "08_modelo_final.json"
ruta_cfg.write_text(json.dumps(config, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
huella = hashlib.sha256(ruta_cfg.read_bytes()).hexdigest()
(CONFIG / "08_modelo_final.sha256").write_text(f"{huella}  08_modelo_final.json\n")

with open(OUT / "08_seleccion_resumen.json", "w", encoding="utf-8") as f:
    json.dump({"candidatos": candidatos, "faltan": faltan, "ganador_por_mae": ganador, "elegido": elegido,
               "pasos_regla": regla.to_dict(orient="records"),
               "ocho_originales": {"ganador_por_mae": ganador_8, "elegido": elegido_8,
                                   "pasos_regla": regla_8.to_dict(orient="records")},
               "metricas_validacion": tabla.set_index("modelo").to_dict(orient="index"),
               "vs_referencia": vs_ref.to_dict(orient="records"), "p2": p2.to_dict(orient="records"),
               "mae_por_operadora": oper.to_dict(orient="index"),
               "rama_max_entrenamiento_m": rama_max,
               "versiones_por_modelo": {k: v.get("versiones") for k, v in J.items() if v},
               "versiones_seleccion": c.versiones(), "sha256_tabla": sha,
               "sha256_config": huella}, f, ensure_ascii=False, indent=2, default=str)
print(f"\n[OK] Configuración final: {ruta_cfg} (SHA-256 {huella[:12]}…)")
print(f"[OK] Selección lista. Resultados en {OUT} (prefijo 08_)")
