"""
Etapa 10 — Partición aleatoria frente a partición temporal (solo 2016–2023)
TFI Vaca Muerta — Lucila Moreno (código generado con IA, Claude; ver declaración en 10_analisis_errores.md)

Responde la tarea 7 de la etapa 10 y el §5.1 del diseño congelado: ¿cuánto más optimista es el
error medido si se mezclan los años? Usa solo los 987 pozos de 2016–2023 (la prueba no participa)
y compara tres formas de separar 232 pozos para evaluar (el tamaño de la validación 2023):

  temporal         entrenar 2016–2022 y evaluar 2023 (la validación del TFI; una sola partición)
  aleatoria        232 pozos al azar, sin mirar año ni PAD (como train_test_split en clase)
  aleatoria_pad    PAD enteros al azar hasta juntar ~232 pozos (como GroupShuffleSplit): sin
                   vecinos del mismo PAD a los dos lados, pero con años mezclados

Las particiones aleatorias se repiten N veces (por defecto 50, default_rng(2026)). Los modelos usan
los hiperparámetros fijados en la etapa 8 (config/08_modelo_final.json): no se elige nada. Se aplica
la adenda 01 (sin arranque irregular en el ajuste; se evalúan todos). Para que sea rápido, los
modelos con aleatoriedad se entrenan con la semilla 0 (las cinco semillas del diseño son para las
decisiones; esto es un análisis descriptivo).

Uso (desde vm/):
  python src/10_particion_aleatoria.py                       # ref_a, ridge_a, ridge_b, rf_a
  python src/10_particion_aleatoria.py --juntar              # suma los resultados de Colab y redibuja F17
  python src/10_particion_aleatoria.py --modelos tabpfn_a --repeticiones 20 --sufijo _tabpfn  (Colab)
Salidas: resultados/analisis/10_particion_*{sufijo}.csv / .png
"""
import argparse
import hashlib
import importlib.util
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

_spec = importlib.util.spec_from_file_location("prueba09", Path(__file__).with_name("09_prueba.py"))
p9 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(p9)
c, c7, plt = p9.c, p9.c7, p9.plt

BASE = c7.BASE
CONFIG = BASE / "config/08_modelo_final.json"
SHA_CONFIG = "c13a7173550e0225fce4d3403dcd333f31466fa2428dbb1ed2d1e5c19173aeb0"
OUT = BASE / "resultados/analisis"
FIG_DEF = BASE / "informe/figuras"
N_EVAL = 232
SEMILLA_PARTICION = 2026
ESQUEMAS = ["temporal", "aleatoria_pad", "aleatoria"]
NOMBRE_ESQUEMA = {"temporal": "Temporal\n(2016–2022 → 2023)",
                  "aleatoria_pad": "Aleatoria por PAD\n(años mezclados)",
                  "aleatoria": "Aleatoria por pozo\n(como en clase)"}
POR_DEFECTO = ["ref_a", "ridge_a", "ridge_b", "rf_a"]


def leer():
    tabla = c7.SRC
    assert hashlib.sha256(tabla.read_bytes()).hexdigest() == c7.SHA_FILE.read_text().split()[0], "la tabla cambió"
    assert hashlib.sha256(CONFIG.read_bytes()).hexdigest() == SHA_CONFIG, "la configuración cambió"
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    df = pd.read_csv(tabla)
    df = df[df["particion"].isin(["entrenamiento", "validacion"])].reset_index(drop=True)
    assert len(df) == 987 and df["anio_primera_produccion"].between(2016, 2023).all()
    print(f"[OK] Tabla y configuración verificadas · {len(df)} pozos de 2016–2023 (la prueba no se lee)")
    return df, cfg


def particiones(df, n_rep):
    """Lista de (esquema, repetición, índices de evaluación)."""
    out = [("temporal", 0, np.flatnonzero(df["anio_primera_produccion"].values == 2023))]
    rng = np.random.default_rng(SEMILLA_PARTICION)
    pads = df["pad"].values
    tam = pd.Series(pads).value_counts()
    for r in range(n_rep):
        out.append(("aleatoria", r, np.sort(rng.choice(len(df), N_EVAL, replace=False))))
        orden = rng.permutation(tam.index.values)
        acum = np.cumsum(tam.loc[orden].values)
        k = int(np.argmin(np.abs(acum - N_EVAL))) + 1          # PAD enteros, lo más cerca de 232 pozos
        out.append(("aleatoria_pad", r, np.flatnonzero(np.isin(pads, orden[:k]))))
    return out


def correr(df, cfg, modelos, n_rep):
    F = p9.fabricas({m.split(" ")[0] for m in modelos})
    filas = []
    parts = particiones(df, n_rep)
    t0 = time.time()
    for i, (esq, rep, idx) in enumerate(parts):
        ev = np.zeros(len(df), bool); ev[idx] = True
        ajuste, evaluar = df[~ev].reset_index(drop=True), df[ev].reset_index(drop=True)
        y = evaluar["q12_m3"].values
        comparte_pad = float(np.isin(evaluar["pad"], ajuste["pad"]).mean())
        anios = evaluar["anio_primera_produccion"]
        for nombre in modelos:
            base, forma = nombre.split(" ")[0], nombre[-2]
            if base == "referencia_por_area":
                pred, _, _ = p9.referencia(ajuste, evaluar, forma)
            else:
                crear, extra = F[base]
                _, pred = c.ajustar_y_predecir(crear, p9.params_de(cfg, nombre), 0,
                                               c.para_ajuste(ajuste), evaluar, forma, **extra)
            m23 = (anios == 2023).values
            filas.append({"esquema": esq, "repeticion": rep, "modelo": nombre, "n_ajuste": len(ajuste),
                          "comparte_pad_con_ajuste": comparte_pad,
                          "anio_mediano_evaluado": float(anios.median()), **c.metricas(y, pred),
                          "n_2023": int(m23.sum()),
                          "suma_error_abs_2023_m3": float(np.abs(pred[m23] - y[m23]).sum())})
        if (i + 1) % 10 == 0 or i == len(parts) - 1:
            print(f"  {i + 1}/{len(parts)} particiones ({time.time() - t0:.0f} s)")
    return pd.DataFrame(filas)


def resumir(rep):
    g = rep.groupby(["modelo", "esquema"])
    res = g.agg(particiones=("mae_m3", "size"), mae_m3=("mae_m3", "mean"),
                mae_p05_m3=("mae_m3", lambda s: s.quantile(0.05)), mae_p95_m3=("mae_m3", lambda s: s.quantile(0.95)),
                r2=("r2", "mean"), r2_p05=("r2", lambda s: s.quantile(0.05)), r2_p95=("r2", lambda s: s.quantile(0.95)),
                sesgo_medio_m3=("sesgo_medio_m3", "mean"),
                comparte_pad_con_ajuste=("comparte_pad_con_ajuste", "mean")).reset_index()
    tem = res[res["esquema"] == "temporal"].set_index("modelo")["mae_m3"]
    res["mae_respecto_temporal"] = res["mae_m3"] / res["modelo"].map(tem) - 1
    # Mismos pozos: error de los pozos de 2023 cuando caen en la evaluación (se juntan todas las repeticiones)
    s23 = g[["suma_error_abs_2023_m3", "n_2023"]].sum()
    res = res.merge((s23["suma_error_abs_2023_m3"] / s23["n_2023"]).rename("mae_pozos_2023_m3").reset_index(),
                    on=["modelo", "esquema"])
    res = res.merge(s23["n_2023"].rename("evaluaciones_pozos_2023").reset_index(), on=["modelo", "esquema"])
    # Misma partición: ventaja sobre la referencia (a) = MAE(modelo) − MAE(referencia), promedio de repeticiones
    ref = rep[rep["modelo"] == p9.REF].set_index(["esquema", "repeticion"])["mae_m3"]
    v = rep.assign(dif=rep["mae_m3"].values - ref.loc[list(zip(rep["esquema"], rep["repeticion"]))].values)
    gv = v.groupby(["modelo", "esquema"])["dif"]
    res = res.merge(pd.DataFrame({"ventaja_vs_referencia_m3": gv.mean(),
                                  "ventaja_p05_m3": gv.quantile(0.05), "ventaja_p95_m3": gv.quantile(0.95),
                                  "repeticiones_con_ventaja": gv.apply(lambda s: float(np.mean(s < 0)))}).reset_index(),
                    on=["modelo", "esquema"])
    res["orden"] = res["esquema"].map({e: i for i, e in enumerate(ESQUEMAS)})
    return res.sort_values(["modelo", "orden"]).drop(columns="orden")


def grafico(res, rep, ruta, defensa=False, texto_rep=None):
    """Tres paneles comparables entre esquemas: error en los mismos pozos de 2023, ventaja sobre la
    referencia dentro de cada partición y R²."""
    mods = [m for m in c.ORDEN if m in set(res["modelo"])]
    otros = [m for m in mods if m != p9.REF]
    fig, axs = plt.subplots(1, 3, figsize=(15, 4.9))
    x = np.arange(len(ESQUEMAS))
    paneles = [(axs[0], mods, "mae_pozos_2023_m3", None, None, 1000),
               (axs[1], otros, "ventaja_vs_referencia_m3", "ventaja_p05_m3", "ventaja_p95_m3", 1000),
               (axs[2], mods, "r2", "r2_p05", "r2_p95", 1)]
    for ax, ms, col, lo, hi, esc in paneles:
        w = 0.8 / len(ms)
        for k, m in enumerate(ms):
            v = res[res["modelo"] == m].set_index("esquema").loc[ESQUEMAS]
            pos = x + (k - (len(ms) - 1) / 2) * w
            ax.bar(pos, v[col] / esc, w, color=c.color(m), hatch="///" if c.es_b(m) else None,
                   edgecolor="white", lw=0, label=c.ETIQ[m])
            if lo:
                err = np.vstack([(v[col] - v[lo]) / esc, (v[hi] - v[col]) / esc]); err[:, 0] = 0
                ax.errorbar(pos, v[col] / esc, yerr=err, fmt="none", ecolor=c.TINTA, lw=0.9, capsize=2)
        ax.set_xticks(x); ax.set_xticklabels([NOMBRE_ESQUEMA[e] for e in ESQUEMAS], fontsize=8); c.estilo(ax)
    n_rep = texto_rep or f"{rep['repeticion'].max() + 1} repeticiones"
    axs[0].set_ylabel("MAE (miles de m³)")
    axs[0].set_title("Error en los mismos pozos de 2023\n(cuando caen en la evaluación)", fontsize=9.5)
    cp = res.groupby("esquema")["comparte_pad_con_ajuste"].mean()
    for i, e in enumerate(ESQUEMAS):
        axs[0].text(i, 0.5, f"{cp[e]:.0%} comparte\nPAD con el ajuste", ha="center", fontsize=7.2,
                    color="white", fontweight="bold")
    axs[1].axhline(0, color=c.GRIS, lw=1)
    axs[1].set_ylabel("MAE(modelo) − MAE(referencia), miles de m³")
    axs[1].set_title("Ventaja sobre la referencia en la misma partición\n(más negativo = el modelo parece "
                     f"mejor)\nbarra fina: p5–p95 de {n_rep}", fontsize=9)
    axs[2].axhline(0, color=c.GRIS, lw=1)
    axs[2].set_ylabel("R²"); axs[2].set_title("R² medido", fontsize=9.5)
    axs[2].legend(fontsize=7.5, frameon=False, loc="upper left")
    if defensa:
        fig.suptitle("Mezclar años y PAD hace que los modelos parezcan mejores de lo que son con pozos futuros",
                     x=0.02, ha="left", fontsize=11)
    fig.tight_layout()
    fig.savefig(ruta.with_suffix(".png"), dpi=200 if defensa else 160)
    if defensa:
        fig.savefig(ruta.with_suffix(".svg"))
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelos", default=",".join(POR_DEFECTO))
    ap.add_argument("--repeticiones", type=int, default=50)
    ap.add_argument("--sufijo", default="")
    a = ap.parse_args()
    modelos = [p9.CORTOS[m] for m in a.modelos.split(",")]
    if p9.REF not in modelos:                      # la referencia se necesita para la ventaja
        modelos = [p9.REF] + modelos
    OUT.mkdir(parents=True, exist_ok=True)
    df, cfg = leer()
    rep = correr(df, cfg, modelos, a.repeticiones)
    res = resumir(rep)
    # Control: la partición temporal reproduce la validación 2023 de la etapa 8 en los deterministas
    val8 = {"referencia_por_area (a)": 10698.30, "ridge (a)": 11272.06, "ridge (b)": 10210.0}
    for m, v in val8.items():
        if m in modelos:
            obs = res[(res["modelo"] == m) & (res["esquema"] == "temporal")]["mae_m3"].iat[0]
            assert abs(obs - v) < 1, f"{m}: la partición temporal no reproduce la etapa 8 ({obs:.1f})"
            print(f"[OK] {c.ETIQ[m]} temporal = {obs:,.1f} m³ (etapa 8: {v:,.0f})")
    # Con semillas: la etapa 8 promedió cinco; acá se usa la semilla 0 (aviso si difiere más de 2 %)
    for m, v in {"random_forest (a)": 9994.0, "tabpfn (a)": 9477.0}.items():
        if m in modelos:
            obs = res[(res["modelo"] == m) & (res["esquema"] == "temporal")]["mae_m3"].iat[0]
            print(f"{'[OK]' if abs(obs / v - 1) < 0.02 else '[AVISO]'} {c.ETIQ[m]} temporal (semilla 0) = "
                  f"{obs:,.1f} m³ (etapa 8, promedio de 5 semillas: {v:,.0f})")
    rep.to_csv(OUT / f"10_particion_repeticiones{a.sufijo}.csv", index=False)
    res.to_csv(OUT / f"10_particion_resumen{a.sufijo}.csv", index=False)
    grafico(res, rep, OUT / f"10_particion_aleatoria_vs_temporal{a.sufijo}")
    if not a.sufijo:
        FIG_DEF.mkdir(parents=True, exist_ok=True)
        grafico(res, rep, FIG_DEF / "F17_particion_aleatoria_vs_temporal", defensa=True)
    print(res.round(3).to_string())
    print(f"[OK] Listo. Resultados en {OUT}")


def juntar_con_colab():
    """Junta los resultados de este entorno con los de Colab (sufijo _tabpfn) y redibuja el gráfico
    y la figura F17 con todos los modelos. No recalcula nada."""
    res = [pd.read_csv(OUT / "10_particion_resumen.csv")]
    rep = [pd.read_csv(OUT / "10_particion_repeticiones.csv")]
    f = OUT / "10_particion_resumen_tabpfn.csv"
    if f.exists():
        r2 = pd.read_csv(f); res.append(r2[r2["modelo"] != p9.REF])
        p2 = pd.read_csv(OUT / "10_particion_repeticiones_tabpfn.csv"); rep.append(p2[p2["modelo"] != p9.REF])
    res, rep = pd.concat(res, ignore_index=True), pd.concat(rep, ignore_index=True)
    res.to_csv(OUT / "10_particion_resumen_todos.csv", index=False)
    txt = "50 repeticiones; TabPFN (a): 20"
    grafico(res, rep, OUT / "10_particion_aleatoria_vs_temporal", texto_rep=txt)
    grafico(res, rep, FIG_DEF / "F17_particion_aleatoria_vs_temporal", defensa=True, texto_rep=txt)
    print(f"[OK] Juntados {sorted(set(res['modelo']))}")


if __name__ == "__main__" and "--juntar" in __import__("sys").argv:
    juntar_con_colab()
elif __name__ == "__main__":
    main()
