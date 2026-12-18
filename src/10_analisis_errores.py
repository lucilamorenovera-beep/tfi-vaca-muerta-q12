"""
Etapa 10 — Análisis de errores de la prueba 2024–2025 (sin reentrenar)
TFI Vaca Muerta — Lucila Moreno (código generado con IA, Claude; ver declaración en 10_analisis_errores.md)

No entrena ni elige nada. Lee las predicciones que guardó la etapa 9
(resultados/prueba/predicciones.csv, con la huella registrada en 09_apertura.json), las del ensayo
2023 (resultados/prueba_ensayo/predicciones.csv) y la tabla de pozos (huella verificada), y calcula:

  1. predicho frente a observado por año de prueba (referencia (a) y TabPFN (a));
  2. sesgo por año: 2023 (modelos entrenados con 2016–2022) y 2024, 2025 (entrenados con 2016–2023);
  3. error según la longitud de la rama, con los 9 pozos que superan la rama máxima de
     entrenamiento (4477 m), y el error de la referencia según la rama relativa a su área;
  4. error por operadora (YPF frente al resto y cada operadora con 10 pozos o más);
  5. pozos resueltos por respaldo (área con < 5 pozos en 2016–2023) frente al resto;
  6. error según los meses en cero del primer año y los pozos con mayor error.

Convenciones (las del diseño): el MAE de un modelo con semillas es el promedio de los MAE de las
cinco semillas; el sesgo es predicción − observado; para los gráficos de dispersión y la tabla de
pozos se usa la predicción promedio de las semillas. Bootstrap por PAD con la clase de 07_comun.py
(2000 réplicas, default_rng(2026)).

Uso (desde vm/):  python src/10_analisis_errores.py
Salidas: resultados/analisis/10_*.csv, 10_*.png y 10_analisis_resumen.json
"""
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd

_spec = importlib.util.spec_from_file_location("comun8", Path(__file__).with_name("08_comun.py"))
c = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(c)
plt = c.plt

BASE = c.c7.BASE
TABLA = BASE / "datos/procesados/tabla_pozos.csv"
TABLA_SHA = BASE / "datos/procesados/tabla_pozos.sha256"
PRED = BASE / "resultados/prueba/predicciones.csv"
APERTURA = BASE / "resultados/prueba/09_apertura.json"
ENSAYO = BASE / "resultados/prueba_ensayo/predicciones.csv"
OUT = BASE / "resultados/analisis"
FIG_DEF = BASE / "informe/figuras"

REF, REF_B, TPF = "referencia_por_area (a)", "referencia_por_area (b)", "tabpfn (a)"
PRINCIPALES = [REF, TPF]
CONTRASTE = [REF, REF_B, "ridge (a)", "ridge (b)", "random_forest (b)", TPF]
RAMA_MAX_TRAIN = 4477.0          # rama máxima de 2016–2022 (etapa 7); en 2016–2023 es la misma
BINS_RAMA = [0, 2000, 2500, 3000, 3500, 4000, RAMA_MAX_TRAIN, 1e9]
ETQ_RAMA = ["< 2000", "2000–2500", "2500–3000", "3000–3500", "3500–4000", "4000–4477", "> 4477"]
MIN_POZOS_OPERADORA = 10


def sha256(ruta):
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


def leer():
    assert sha256(TABLA) == TABLA_SHA.read_text().split()[0], "la tabla cambió"
    sello = json.loads(APERTURA.read_text(encoding="utf-8"))
    assert sello["estado"] == "completada" and sha256(PRED) == sello["sha256_predicciones"], \
        "predicciones.csv no coincide con el sello de la etapa 9"
    print(f"[OK] Tabla {sha256(TABLA)[:12]}… · predicciones {sello['sha256_predicciones'][:12]}… (sello del "
          f"{sello['fecha_apertura'][:10]})")
    t = pd.read_csv(TABLA)
    p = pd.read_csv(PRED)
    e = pd.read_csv(ENSAYO)
    assert set(p["modelo"]) == set(c.ORDEN) and (e["anio_primera_produccion"] == 2023).all()
    return t, p, e


def matrices(p, ids):
    """{modelo: matriz pozos × semillas} en el orden de `ids`."""
    out = {}
    for m, g in p.groupby("modelo"):
        w = g.pivot_table(index="idpozo", columns=g["semilla"].fillna(-1), values="prediccion_q12_m3")
        out[m] = w.loc[ids].values
    return out


def resumen_error(P, y):
    E = P - y[:, None]
    maes = np.abs(E).mean(0)
    return {"n_pozos": int(len(y)), "mae_m3": float(maes.mean()),
            "sesgo_medio_m3": float(E.mean()), "mediana_error_m3": float(np.median(E.mean(1))),
            "mediana_error_relativo": float(np.mean(np.median(np.abs(E) / y[:, None], 0)))}


def tabla_grupos(d, M, grupos, modelos):
    y = d["q12_m3"].values
    filas = []
    for gname, mask in grupos.items():
        if mask.sum() == 0:
            continue
        for m in modelos:
            filas.append({"grupo": gname, "modelo": m, **resumen_error(M[m][mask], y[mask])})
    return pd.DataFrame(filas)


def bootstrap_en(d, M, mask, a, b):
    sub = d[mask].reset_index(drop=True)
    return c.Bootstrap(sub).comparar(a, M[a][mask], b, M[b][mask])


def fmt(v):
    return f"{v:,.0f}".replace(",", ".")


# ---- 1. Predicho frente a observado -------------------------------------------------------
def grafico_dispersion(d, M, ruta):
    y = d["q12_m3"].values
    fig, axs = plt.subplots(2, 2, figsize=(10, 9.2), sharex=True, sharey=True)
    filas = []
    for j, anio in enumerate([2024, 2025]):
        mask = (d["anio_primera_produccion"] == anio).values
        for i, m in enumerate(PRINCIPALES):
            ax = axs[i, j]
            yh = M[m][mask].mean(1)
            rel = np.abs(yh - y[mask]) / y[mask]
            filas.append({"modelo": m, "anio": anio, "n_pozos": int(mask.sum()),
                          "dentro_25pct": float(np.mean(rel <= 0.25)),
                          "dentro_50pct": float(np.mean(rel <= 0.50)),
                          "sobre_el_doble_o_bajo_la_mitad": float(np.mean((yh > 2 * y[mask]) | (yh < 0.5 * y[mask])))})
            ax.scatter(y[mask] / 1000, yh / 1000, s=12, alpha=0.55, color=c.color(m), edgecolor="none")
            lim = np.array([1, 260])
            ax.plot(lim, lim, color=c.TINTA, lw=1)
            ax.fill_between(lim, lim * 0.75, lim * 1.25, color=c.GRIS, alpha=0.18, lw=0)
            ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(*lim); ax.set_ylim(*lim)
            mae = np.abs(M[m][mask] - y[mask, None]).mean(0).mean()
            ax.set_title(f"{c.ETIQ[m]} · {anio} ({mask.sum()} pozos)\nMAE {fmt(mae)} m³ · "
                         f"{np.mean(rel <= 0.25):.0%} de los pozos dentro de ±25 %", fontsize=9.5)
            c.estilo(ax)
            if i == 1:
                ax.set_xlabel("Q12 observado (miles de m³, escala log)")
            if j == 0:
                ax.set_ylabel("Q12 predicho (miles de m³, escala log)")
    fig.suptitle("Predicho frente a observado en la prueba (banda gris: ±25 %)", x=0.02, ha="left",
                 fontsize=11)
    fig.tight_layout(); fig.savefig(ruta, dpi=160); plt.close(fig)
    return pd.DataFrame(filas)


# ---- 2. Sesgo por año ---------------------------------------------------------------------
def sesgo_por_anio(d, M, e):
    filas = []
    ids23 = sorted(e["idpozo"].unique())
    y23 = e.drop_duplicates("idpozo").set_index("idpozo").loc[ids23, "observado_q12_m3"].values
    M23 = matrices(e, ids23)
    for m in c.ORDEN:
        filas.append({"modelo": m, "anio": 2023, "entrenado_con": "2016–2022", **resumen_error(M23[m], y23)})
    y = d["q12_m3"].values
    for anio in [2024, 2025]:
        mask = (d["anio_primera_produccion"] == anio).values
        for m in c.ORDEN:
            filas.append({"modelo": m, "anio": anio, "entrenado_con": "2016–2023",
                          **resumen_error(M[m][mask], y[mask])})
    return pd.DataFrame(filas)


def grafico_sesgo(s, ruta):
    mods = [REF, "ridge (a)", "ridge (b)", "random_forest (a)", "lightgbm (a)", TPF]
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.4))
    for ax, col, tit in [(axs[0], "sesgo_medio_m3", "Sesgo medio (predicho − observado)"),
                         (axs[1], "mediana_error_m3", "Mediana del error (predicho − observado)")]:
        for m in mods:
            v = s[s["modelo"] == m].sort_values("anio")
            ax.plot(v["anio"], v[col] / 1000, marker="s" if c.es_b(m) else "o", color=c.color(m),
                    ls="--" if c.es_b(m) else "-", lw=2.2 if m in PRINCIPALES else 1.3,
                    label=c.ETIQ[m])
        ax.axhline(0, color=c.GRIS, lw=1)
        ax.axvspan(2022.6, 2023.4, color=c.GRIS, alpha=0.12, lw=0)
        ax.set_xticks([2023, 2024, 2025]); ax.set_xticklabels(["2023\n(validación)", "2024", "2025"])
        ax.set_ylabel("miles de m³ (> 0 sobrestima)"); ax.set_title(tit, fontsize=10); c.estilo(ax)
    axs[0].legend(fontsize=8, frameon=False, ncol=2, loc="lower left")
    fig.tight_layout(); fig.savefig(ruta, dpi=160); plt.close(fig)


# ---- 3. Rama -----------------------------------------------------------------------------
def error_por_rama(d, M):
    tramos = pd.cut(d["rama_m"], BINS_RAMA, labels=ETQ_RAMA, right=True)
    grupos = {str(k): (tramos == k).values for k in ETQ_RAMA}
    return tabla_grupos(d, M, grupos, c.ORDEN)


def grafico_rama(tr, ruta):
    mods = [REF, REF_B, "ridge (a)", "ridge (b)", "random_forest (b)", TPF]
    n = tr[tr["modelo"] == REF].set_index("grupo")["n_pozos"]
    fig, axs = plt.subplots(1, 2, figsize=(12.5, 4.6))
    x = np.arange(len(ETQ_RAMA))
    for m in mods:
        v = tr[tr["modelo"] == m].set_index("grupo").loc[ETQ_RAMA]
        kw = dict(marker="s" if c.es_b(m) else "o", color=c.color(m), ls="--" if c.es_b(m) else "-",
                  lw=2.2 if m in PRINCIPALES else 1.2, label=c.ETIQ[m])
        axs[0].plot(x, v["mae_m3"] / 1000, **kw)
        axs[1].plot(x, v["sesgo_medio_m3"] / 1000, **kw)
    for ax in axs:
        ax.set_xticks(x); ax.set_xticklabels([f"{e}\n(n={n[e]})" for e in ETQ_RAMA], fontsize=7.5)
        ax.axvspan(len(ETQ_RAMA) - 1.5, len(ETQ_RAMA) - 0.5, color=c.GRIS, alpha=0.15, lw=0)
        ax.set_xlabel("Longitud de rama (m) · sombreado: fuera del rango de entrenamiento"); c.estilo(ax)
    axs[0].set_ylabel("MAE (miles de m³)"); axs[0].set_title("Error absoluto medio por tramo de rama", fontsize=10)
    axs[1].axhline(0, color=c.GRIS, lw=1)
    axs[1].set_ylabel("miles de m³ (> 0 sobrestima)"); axs[1].set_title("Sesgo medio por tramo de rama", fontsize=10)
    axs[0].legend(fontsize=8, frameon=False)
    fig.tight_layout(); fig.savefig(ruta, dpi=160); plt.close(fig)


def pozos_rama_extrema(d, M):
    mask = (d["rama_m"] > RAMA_MAX_TRAIN).values
    o = d.loc[mask, ["idpozo", "sigla", "anio_primera_produccion", "operadora", "area", "rama_m",
                     "q12_m3", "q12_por_m"]].copy()
    for m in c.ORDEN:
        o[f"pred_{m}"] = M[m][mask].mean(1)
    return o.sort_values("rama_m").reset_index(drop=True)


def referencia_rama_relativa(d, M, ajuste):
    """Error de la referencia (y de TabPFN como contraste) según la rama del pozo dividida por la
    mediana de rama de su área en 2016–2023 (solo pozos cuya área tiene >= 5 pozos)."""
    n_area = ajuste.groupby("area").size()
    ok = set(n_area[n_area >= c.MIN_POZOS_RESPALDO].index)
    med = ajuste.groupby("area")["rama_m"].median()
    mask = d["area"].isin(ok).values
    rel = (d["rama_m"] / d["area"].map(med)).values
    q = pd.qcut(rel[mask], 5)
    etiquetas = [f"{iv.left:.2f}–{iv.right:.2f}" for iv in q.categories]
    sub = d[mask].reset_index(drop=True)
    Msub = {m: M[m][mask] for m in [REF, REF_B, TPF, "ridge (b)"]}
    grupos = {etiquetas[k]: (q.codes == k) for k in range(5)}
    tabla = tabla_grupos(sub, Msub, grupos, list(Msub))
    anio = sub.assign(rel=rel[mask]).groupby("anio_primera_produccion")["rel"].median()
    corr = float(np.corrcoef(rel[mask], M[REF][mask, 0] - sub["q12_m3"].values)[0, 1])
    return tabla, etiquetas, anio, corr, int(mask.sum())


def grafico_rama_relativa(tabla, etiquetas, ruta):
    fig, ax = plt.subplots(figsize=(8.5, 4.3))
    x = np.arange(len(etiquetas))
    for m in [REF, REF_B, "ridge (b)", TPF]:
        v = tabla[tabla["modelo"] == m].set_index("grupo").loc[etiquetas]
        ax.plot(x, v["sesgo_medio_m3"] / 1000, marker="s" if c.es_b(m) else "o", color=c.color(m),
                ls="--" if c.es_b(m) else "-", lw=2.2 if m in PRINCIPALES else 1.2, label=c.ETIQ[m])
    ax.axhline(0, color=c.GRIS, lw=1)
    ax.set_xticks(x); ax.set_xticklabels(etiquetas, fontsize=8)
    ax.set_xlabel("Rama del pozo ÷ rama mediana de su área en 2016–2023 (quintiles)")
    ax.set_ylabel("Sesgo medio (miles de m³, > 0 sobrestima)")
    ax.set_title("La referencia subestima los pozos más largos que los típicos de su área", fontsize=10)
    ax.legend(fontsize=8, frameon=False); c.estilo(ax)
    fig.tight_layout(); fig.savefig(ruta, dpi=160); plt.close(fig)


# ---- 4. Operadora ---------------------------------------------------------------------------
def error_por_operadora(d, M):
    """Grupos: «resto de operadoras» y cada operadora con 10 pozos o más (YPF S.A. incluida)."""
    grupos = {"resto de operadoras": (d["operadora"] != c.OPERADORA_YPF).values}
    cuenta = d["operadora"].value_counts()
    for op in cuenta[cuenta >= MIN_POZOS_OPERADORA].index:
        grupos[op] = (d["operadora"] == op).values
    tabla = tabla_grupos(d, M, grupos, c.ORDEN)
    boots = []
    for g in [c.OPERADORA_YPF, "resto de operadoras"]:
        for m in [TPF, "random_forest (b)", "ridge (b)"]:
            boots.append({"grupo": g, **bootstrap_en(d, M, grupos[g], m, REF)})
    return tabla, pd.DataFrame(boots)


def grafico_operadora(tabla, ruta):
    tot = tabla[tabla["modelo"] == REF].set_index("grupo")
    ops = [g for g in tot.index if g != "resto de operadoras"]
    ops = sorted(ops, key=lambda g: -tot.loc[g, "n_pozos"])
    mods = [REF, "ridge (b)", "random_forest (b)", TPF]
    fig, axs = plt.subplots(1, 2, figsize=(12.5, 4.6))
    w = 0.2
    x = np.arange(len(ops))
    for k, m in enumerate(mods):
        v = tabla[tabla["modelo"] == m].set_index("grupo").loc[ops]
        axs[0].bar(x + (k - 1.5) * w, v["mae_m3"] / 1000, w, color=c.color(m), label=c.ETIQ[m],
                   hatch="///" if c.es_b(m) else None, edgecolor="white", lw=0)
        axs[1].bar(x + (k - 1.5) * w, v["sesgo_medio_m3"] / 1000, w, color=c.color(m),
                   hatch="///" if c.es_b(m) else None, edgecolor="white", lw=0)
    corto = lambda s: (s.replace(" S.A.", "").replace(" ARGENTINA", "").replace(" S.R.L.", "")
                       .replace("PAN AMERICAN ENERGY", "PAE").title())
    for ax in axs:
        ax.set_xticks(x)
        ax.set_xticklabels([f"{corto(o)}\n(n={int(tot.loc[o, 'n_pozos'])})" for o in ops], fontsize=7.5)
        c.estilo(ax)
    axs[0].set_ylabel("MAE (miles de m³)"); axs[0].set_title("Error por operadora (10 pozos o más)", fontsize=10)
    axs[1].axhline(0, color=c.GRIS, lw=1); axs[1].set_ylabel("miles de m³ (> 0 sobrestima)")
    axs[1].set_title("Sesgo medio por operadora", fontsize=10)
    axs[0].legend(fontsize=8, frameon=False)
    fig.tight_layout(); fig.savefig(ruta, dpi=160); plt.close(fig)


# ---- 5. Respaldo, meses en cero y peores pozos ----------------------------------------------
def respaldo(d, M, ajuste):
    n_area = ajuste.groupby("area").size()
    ok = set(n_area[n_area >= c.MIN_POZOS_RESPALDO].index)
    resp = ~d["area"].isin(ok).values
    nuevas = ~d["area"].isin(set(n_area.index)).values
    grupos = {"respaldo (área con < 5 pozos)": resp, "área con 5 pozos o más": ~resp,
              "área sin ningún pozo en 2016–2023": nuevas}
    tabla = tabla_grupos(d, M, grupos, c.ORDEN)
    areas = d.loc[resp].groupby("area").size().sort_values(ascending=False)
    areas = pd.DataFrame({"area": areas.index, "pozos_prueba": areas.values,
                          "pozos_2016_2023": [int(n_area.get(a, 0)) for a in areas.index]})
    return tabla, areas


def meses_cero(d, M):
    mc = d["meses_cero"].values
    grupos = {"0 meses en cero": mc == 0, "1 o 2 meses en cero": (mc >= 1) & (mc <= 2),
              "3 o más meses en cero": mc >= 3}
    return tabla_grupos(d, M, grupos, [REF, "ridge (b)", "random_forest (b)", TPF])


def peores_pozos(d, M, n=15):
    y = d["q12_m3"].values
    o = d[["idpozo", "sigla", "anio_primera_produccion", "operadora", "area", "rama_m", "meses_cero",
           "arranque_irregular", "q12_m3"]].copy()
    o["pred_tabpfn_a"] = M[TPF].mean(1)
    o["error_tabpfn_a"] = o["pred_tabpfn_a"] - y
    o["pred_referencia_a"] = M[REF][:, 0]
    o["error_referencia_a"] = o["pred_referencia_a"] - y
    o["error_relativo_tabpfn_a"] = o["error_tabpfn_a"] / y
    return o.reindex(o["error_tabpfn_a"].abs().sort_values(ascending=False).index).head(n)


# ---- 6. Figura de defensa: dónde sirve y dónde no ----------------------------------------
def figura_defensa(d, M, ruta):
    y = d["q12_m3"].values
    ypf = (d["operadora"] == c.OPERADORA_YPF).values
    larga = (d["rama_m"] > c.UMBRAL_RAMA_LARGA).values
    mc = d["meses_cero"].values >= 3
    seg = [("Todos", np.ones(len(d), bool)),
           ("2024", (d["anio_primera_produccion"] == 2024).values),
           ("2025", (d["anio_primera_produccion"] == 2025).values),
           ("YPF", ypf), ("Resto de operadoras", ~ypf),
           (f"Rama ≤ {c.UMBRAL_RAMA_LARGA} m", ~larga), (f"Rama > {c.UMBRAL_RAMA_LARGA} m", larga),
           (f"Rama > {RAMA_MAX_TRAIN:.0f} m", (d["rama_m"] > RAMA_MAX_TRAIN).values),
           ("3 o más meses en cero", mc)]
    fig, ax = plt.subplots(figsize=(9.5, 5.2))
    for i, (nom, mask) in enumerate(seg):
        r = np.abs(M[REF][mask] - y[mask, None]).mean(0).mean() / 1000
        tp = np.abs(M[TPF][mask] - y[mask, None]).mean(0).mean() / 1000
        ax.plot([r, tp], [i, i], color=c.GRIS, lw=2, zorder=1)
        ax.scatter(r, i, color=c.color(REF), s=55, zorder=2, label="Referencia (a), principal" if i == 0 else None)
        ax.scatter(tp, i, color=c.color(TPF), s=55, zorder=2, label="TabPFN (a), secundario" if i == 0 else None)
        ax.text(max(r, tp) + 0.6, i, f"n={mask.sum()}", va="center", fontsize=8, color="#666")
    ax.set_yticks(range(len(seg))); ax.set_yticklabels([s[0] for s in seg]); ax.set_ylim(len(seg) - 0.5, -0.5)
    ax.set_xlabel("MAE en la prueba 2024–2025 (miles de m³)")
    ax.set_title("Dónde sirve el modelo y dónde no: error por grupo de pozos", fontsize=10.5)
    ax.legend(frameon=False, fontsize=8.5, loc="center right"); c.estilo(ax)
    ax.grid(axis="x", color="#e3e3e0"); ax.grid(axis="y", visible=False)
    fig.tight_layout(); fig.savefig(ruta.with_suffix(".png"), dpi=200); fig.savefig(ruta.with_suffix(".svg"))
    plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    t, p, e = leer()
    d = t[t["particion"] == "prueba"].sort_values("idpozo").reset_index(drop=True)
    ajuste = t[t["particion"] != "prueba"]
    obs = p.drop_duplicates("idpozo").set_index("idpozo").loc[d["idpozo"], "observado_q12_m3"].values
    assert np.allclose(obs, d["q12_m3"].values), "los observados no coinciden con la tabla"
    M = matrices(p, d["idpozo"].values)
    y = d["q12_m3"].values
    mae_ref = np.abs(M[REF] - y[:, None]).mean()
    assert abs(mae_ref - 13087.3) < 1, "el MAE de la referencia no reproduce la etapa 9"
    print(f"[OK] {len(d)} pozos de prueba · MAE referencia (a) {mae_ref:,.1f} m³ (etapa 9: 13.087)")
    res = {"pozos_prueba": len(d)}

    disp = grafico_dispersion(d, M, OUT / "10_predicho_vs_observado.png")
    disp.to_csv(OUT / "10_predicho_vs_observado.csv", index=False)

    s = sesgo_por_anio(d, M, e)
    s.to_csv(OUT / "10_sesgo_por_anio.csv", index=False)
    grafico_sesgo(s, OUT / "10_sesgo_por_anio.png")

    tr = error_por_rama(d, M)
    tr.to_csv(OUT / "10_error_por_rama.csv", index=False)
    grafico_rama(tr, OUT / "10_error_por_rama.png")
    ext = pozos_rama_extrema(d, M)
    ext.to_csv(OUT / "10_pozos_rama_mayor_4477.csv", index=False)
    mask_ext = (d["rama_m"] > RAMA_MAX_TRAIN).values
    res["rama_mayor_4477"] = {m: resumen_error(M[m][mask_ext], y[mask_ext]) for m in c.ORDEN}
    trr, etq, anio_rel, corr, n_rel = referencia_rama_relativa(d, M, ajuste)
    trr.to_csv(OUT / "10_referencia_rama_relativa.csv", index=False)
    grafico_rama_relativa(trr, etq, OUT / "10_referencia_rama_relativa.png")
    res["rama_relativa"] = {"pozos": n_rel, "correlacion_error_referencia": corr,
                            "mediana_por_anio": {int(k): float(v) for k, v in anio_rel.items()}}

    to, bo = error_por_operadora(d, M)
    to.to_csv(OUT / "10_error_por_operadora.csv", index=False)
    bo.to_csv(OUT / "10_bootstrap_operadora.csv", index=False)
    grafico_operadora(to, OUT / "10_error_por_operadora.png")

    trs, areas = respaldo(d, M, ajuste)
    trs.to_csv(OUT / "10_respaldo.csv", index=False)
    areas.to_csv(OUT / "10_respaldo_areas.csv", index=False)
    mresp = ~d["area"].isin(set(ajuste.groupby("area").size()[lambda s: s >= 5].index)).values
    res["respaldo"] = {"pozos": int(mresp.sum()),
                       "bootstrap_tabpfn_vs_referencia_respaldo": bootstrap_en(d, M, mresp, TPF, REF),
                       "bootstrap_tabpfn_vs_referencia_resto": bootstrap_en(d, M, ~mresp, TPF, REF)}

    meses_cero(d, M).to_csv(OUT / "10_meses_cero.csv", index=False)
    peores_pozos(d, M).to_csv(OUT / "10_peores_pozos.csv", index=False)

    FIG_DEF.mkdir(parents=True, exist_ok=True)
    figura_defensa(d, M, FIG_DEF / "F16_donde_sirve")

    (OUT / "10_analisis_resumen.json").write_text(json.dumps(res, indent=2, ensure_ascii=False, default=float),
                                                  encoding="utf-8")
    print(f"[OK] Listo. Resultados en {OUT} y figura de defensa F16 en {FIG_DEF}")


if __name__ == "__main__":
    main()
