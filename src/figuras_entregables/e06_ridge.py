"""Etapa 6: curva de alpha, error de Ridge frente a la referencia, bootstrap, subconjuntos, coeficientes y adenda 01.
Además, la figura F12 para la defensa. Solo entrenamiento y validación (los Q12 de prueba se borran al leer)."""
import os, numpy as np, pandas as pd, matplotlib.pyplot as plt
from estilo import *
from comun import BASE, guardar, fmt, tabla
V = f"{BASE}/resultados/validacion"
RID, REF = "#8a4fd6", "#9aa6b5"   # Ridge (violeta), referencia (gris)
t = tabla()
rd = pd.read_csv(f"{V}/ridge.csv"); rf = pd.read_csv(f"{V}/referencia.csv")
val = rd[["idpozo", "prediccion_q12_m3", "observado_q12_m3", "rama_m", "operadora"]].merge(
    rf[["idpozo", "prediccion_q12_m3"]].rename(columns={"prediccion_q12_m3": "pred_ref"}), on="idpozo").merge(t[["idpozo", "pad"]], on="idpozo")
assert len(val) == 232
val["e_rid"] = val.prediccion_q12_m3 - val.observado_q12_m3; val["e_ref"] = val.pred_ref - val.observado_q12_m3
mae_r, mae_f = val.e_rid.abs().mean(), val.e_ref.abs().mean()
assert round(mae_r, 2) == 11272.06 and round(mae_f, 2) == 10698.30

# Bootstrap por PAD: misma función que src/06_ridge.py (semilla 2026, 2000 réplicas)
g = val.assign(ea=val.e_rid.abs(), eb=val.e_ref.abs()).groupby("pad").agg(sa=("ea", "sum"), sb=("eb", "sum"), n=("ea", "size"))
idx = np.random.default_rng(2026).integers(0, len(g), size=(2000, len(g)))
dif = (g.sa.values[idx].sum(1) - g.sb.values[idx].sum(1)) / g.n.values[idx].sum(1)
lo, hi = np.percentile(dif, [2.5, 97.5])
assert round(lo) == -1501 and round(hi) == 2640, (lo, hi)
mx = lambda v: fmt(v).replace("-", "−")

# --- 1. Curva de alpha ---
h = pd.read_csv(f"{V}/ridge_hiperparametros.csv")
fig, ax = plt.subplots(figsize=(9.5, 4.6))
ax.plot(h.alpha, h.mae_pliegue_A_m3, color="#86b6ef", marker="o", lw=1.6, label="pliegue A: 2016–2020 → 2021")
ax.plot(h.alpha, h.mae_pliegue_B_m3, color="#1c5cab", marker="o", lw=1.6, label="pliegue B: 2016–2021 → 2022")
ax.plot(h.alpha, h.mae_promedio_m3, color=TEXT, marker="o", lw=2.5, label="promedio (criterio de elección)")
e = h[h.elegido].iloc[0]
ax.scatter([e.alpha], [e.mae_promedio_m3], s=180, facecolor="none", edgecolor=PR, lw=2, zorder=5)
ax.annotate(f"α = 100 elegido\n{mx(e.mae_promedio_m3)} m³", xy=(e.alpha, e.mae_promedio_m3), xytext=(16, 8400), fontsize=8.5, color="#c4501f",
            arrowprops=dict(arrowstyle="-", color="#c4501f", lw=0.8))
ax.set_xscale("log"); ax.set_xticks(h.alpha); ax.set_xticklabels([f"{a:g}".replace(".", ",") for a in h.alpha])
ax.set_xlabel("alpha (escala logarítmica)"); ax.set_ylabel("MAE (m³)"); ax.yaxis.set_major_formatter(lambda v, _: fmt(v))
ax.text(0.1, 7700, "← menos regularización:\nmás varianza", fontsize=8, color=MUTED); ax.text(1000, 7700, "más regularización: →\nmás sesgo", fontsize=8, color=MUTED, ha="right")
ax.legend(frameon=False, fontsize=8.5, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.02))
ax.set_ylim(7500, 12200)
ax.set_title("Elección de alpha con los pliegues internos (2023 no participa)", fontsize=11, weight="bold", pad=22)
fig.text(0.01, -0.03, "Fuente: ridge_hiperparametros.csv. El promedio tiene forma de U y su mínimo no está en un extremo de la lista.", fontsize=7.5, color=MUTED)
guardar(fig, "validacion", "06_curva_alpha")

# --- 2. Error de Ridge frente a la referencia ---
fig, ax = plt.subplots(figsize=(10.5, 4.6))
bins = np.arange(-90000, 60001, 5000)
ax.hist(val.e_ref, bins=bins, histtype="stepfilled", color=REF, alpha=0.55, label=f"referencia por área (MAE {fmt(mae_f)} m³)")
ax.hist(val.e_rid, bins=bins, histtype="step", color=RID, lw=2.2, label=f"Ridge (a) (MAE {fmt(mae_r)} m³)")
ax.axvline(0, color=TEXT, lw=1)
for v, c, lab, ha, dx in [(val.e_ref.mean(), "#5a6b82", "sesgo referencia", "right", -800), (val.e_rid.mean(), RID, "sesgo Ridge", "left", 800)]:
    ax.axvline(v, color=c, lw=1.5, ls="--")
    ax.text(v + dx, 49, f"{lab}\n{mx(v) if v < 0 else '+' + fmt(v)} m³", ha=ha, fontsize=8, color=c)
ax.set_ylim(0, 54); ax.set_xlabel("error = predicción − observado (m³)"); ax.set_ylabel("pozos de validación 2023")
ax.xaxis.set_major_formatter(lambda v, _: mx(v)); ax.legend(frameon=False, fontsize=8.5, loc="upper left")
sob = (val.e_rid > 0).mean() * 100
ax.set_title("Ridge corre el error hacia la sobrestimación; la referencia, hacia la subestimación (validación 2023)", fontsize=11, weight="bold")
fig.text(0.01, -0.03, "La referencia subestima en promedio y Ridge sobrestima: los dos MAE quedan parecidos con errores en sentidos opuestos. Fuente: ridge.csv y referencia.csv.", fontsize=7.5, color=MUTED)
guardar(fig, "validacion", "06_error_ridge_vs_referencia")

# --- 3. Bootstrap ---
fig, ax = plt.subplots(figsize=(9.5, 4.2))
ax.hist(dif, bins=50, color="#cbb6ef", edgecolor="white", lw=0.4)
ax.axvspan(lo, hi, color="#f1ebfb", zorder=0)
ax.axvline(0, color=TEXT, lw=1.3); ax.axvline(mae_r - mae_f, color=RID, lw=2)
ax.text(mae_r - mae_f + 120, ax.get_ylim()[1] * 0.92, f"diferencia observada\n+{fmt(mae_r - mae_f)} m³", color=RID, fontsize=8.5, va="top")
ax.text(hi - 40, ax.get_ylim()[1] * 0.6, f"IC 95 %\n[{mx(lo)}; +{fmt(hi)}]", fontsize=8.5, color=TEXT, ha="right", bbox=dict(fc="white", ec="none", alpha=0.85))
ax.text(-60, ax.get_ylim()[1] * 0.25, "0 = sin\ndiferencia", ha="right", fontsize=8, color=MUTED, bbox=dict(fc="white", ec="none", alpha=0.85))
ax.set_xlabel("MAE(Ridge) − MAE(referencia) en cada réplica (m³)"); ax.set_ylabel("réplicas")
ax.xaxis.set_major_formatter(lambda v, _: mx(v))
ax.set_title("Bootstrap por PAD (2000 réplicas, 63 PAD): el intervalo contiene el 0, la diferencia no es significativa", fontsize=10.5, weight="bold", pad=16)
fig.text(0.01, -0.04, "Se remuestrean PAD enteros, no pozos, porque los pozos de un mismo PAD están correlacionados (diseño §8). Misma función y semilla (2026) que src/06_ridge.py.", fontsize=7.5, color=MUTED)
guardar(fig, "validacion", "06_bootstrap_diferencia")

# --- 4. Subconjuntos ---
s = pd.read_csv(f"{V}/ridge_validacion_subconjuntos.csv")
orden = ["todos", "rama > 3143 m", "rama <= 3143 m", "YPF", "resto de operadoras", "sin mes_faltante_imputado", "con mes_faltante_imputado", "sin arranque_irregular", "con arranque_irregular"]
etq = {"todos": "Todos", "rama > 3143 m": "Rama > 3143 m", "rama <= 3143 m": "Rama ≤ 3143 m", "YPF": "YPF", "resto de operadoras": "Resto de operadoras",
       "sin mes_faltante_imputado": "Sin mes imputado", "con mes_faltante_imputado": "Con mes imputado (Shell)", "sin arranque_irregular": "Sin arranque irregular",
       "con arranque_irregular": "Con arranque irregular"}
fig, ax = plt.subplots(figsize=(10.5, 5.6))
y = np.arange(len(orden))[::-1]
for k, (mod, col, dy) in enumerate([("referencia_por_area (a)", REF, 0.19), ("ridge (a)", RID, -0.19)]):
    d = s[s.modelo == mod].set_index("subconjunto").loc[orden]
    ax.barh(y + dy, d.mae_m3, height=0.36, color=col, label="referencia por área" if k == 0 else "Ridge (a)")
    for yy, v in zip(y + dy, d.mae_m3): ax.text(v + 200, yy, fmt(v), va="center", fontsize=7.8)
nn = s[s.modelo == "ridge (a)"].set_index("subconjunto").loc[orden].n_pozos
ax.set_yticks(y); ax.set_yticklabels([f"{etq[o]} (n={n})" for o, n in zip(orden, nn)], fontsize=8.5)
ax.set_xlabel("MAE en validación 2023 (m³)"); ax.xaxis.set_major_formatter(lambda v, _: fmt(v)); ax.set_xlim(0, 25000)
ax.grid(axis="x", color="#e3e3e0"); ax.grid(axis="y", visible=False); ax.legend(frameon=False, fontsize=8.5, loc="upper right")
ax.set_title("MAE por subconjunto fijo del diseño (§7): Ridge solo gana en ramas largas", fontsize=11, weight="bold")
fig.text(0.01, -0.03, "Los subconjuntos se informan pero no cambian la selección. Con 1 o 14 pozos, la diferencia no es interpretable. Fuente: ridge_validacion_subconjuntos.csv.", fontsize=7.5, color=MUTED)
guardar(fig, "validacion", "06_mae_por_subconjunto")

# --- 5. Coeficientes ---
c = pd.read_csv(f"{V}/ridge_coeficientes.csv")
c = c.reindex(c.efecto_pct.abs().sort_values(ascending=False).index).head(20)[::-1]
def nombre(v):
    v = v.replace("num__", "").replace("cat__", "")
    m = {"rama_m": "rama", "x_lon": "longitud", "y_lat": "latitud", "agua_m3": "agua total", "etapas": "etapas", "arena_t": "arena total",
         "presion_psi": "presión máxima", "etapas_por_1000m": "etapas por 1000 m", "agua_m3_m": "agua por metro", "arena_t_m": "arena por metro",
         "anio_primera_produccion": "año"}
    if v in m: return m[v]
    for p, lab in [("operadora_", "operadora: "), ("area_", "área: "), ("tipo_terminacion_", "terminación: ")]:
        if v.startswith(p):
            r = v[len(p):].title().replace("Ypf S.A.", "YPF").replace("Exxonmobil Exploration Argentina S.R.L.", "ExxonMobil").replace("Del ", "del ").replace("De ", "de ")
            return lab + r
    return v
fig, ax = plt.subplots(figsize=(10, 6.4))
cols = [TR if "num" in v else "#eda100" for v in c.variable]
ax.barh(range(len(c)), c.efecto_pct, color=cols, height=0.62)
for i, v in enumerate(c.efecto_pct):
    ax.text(v + (0.25 if v > 0 else -0.25), i, f"{v:+.1f} %".replace(".", ",").replace("-", "−"), va="center", ha="left" if v > 0 else "right", fontsize=7.8)
ax.set_yticks(range(len(c))); ax.set_yticklabels([nombre(v) for v in c.variable], fontsize=8.3)
ax.axvline(0, color=TEXT, lw=1); ax.set_xlim(-12, 16)
ax.set_xlabel("efecto aproximado sobre Q12 (%): exp(coef) − 1"); ax.grid(axis="x", color="#e3e3e0"); ax.grid(axis="y", visible=False)
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=TR, label="numérica: por 1 desvío estándar"), Patch(color="#eda100", label="categoría: frente al promedio")], frameon=False, fontsize=8.5, loc="lower right")
ax.set_title("Los 20 coeficientes de Ridge más grandes (α = 100, ajuste 2016–2022)", fontsize=11, weight="bold")
fig.text(0.01, -0.04, "Son asociaciones, no efectos causales: rama, etapas, arena y agua están muy correlacionadas (0,77 a 0,92, etapa 4) y Ridge reparte el peso entre ellas.\nEl signo negativo de «etapas por 1000 m» no significa que más etapas reduzcan la producción. Fuente: ridge_coeficientes.csv.", fontsize=7.5, color=MUTED)
guardar(fig, "validacion", "06_coeficientes")

# --- 6. Adenda 01: sensibilidad ---
sr = pd.read_csv(f"{V}/ridge_sensibilidad_resumen.csv")
labs = ["Vigente (adenda 01)\n8 pozos fuera del ajuste", "Diseño original\ntodos en el ajuste", "Sin los 10 más bajos\n(descartada: corte arbitrario)"]
colv = [RID, "#b9c6d6", "#e3e3e0"]
fig, axs = plt.subplots(1, 2, figsize=(11, 4.3), gridspec_kw=dict(wspace=0.3))
for ax, (col, tit) in zip(axs, [("mae_pliegues_m3", "MAE promedio de los pliegues (decide)"), ("mae_validacion_m3", "MAE en validación 2023 (solo se informa)")]):
    ax.bar(range(3), sr[col], color=colv, width=0.6, edgecolor=["none", "none", "#aaa"])
    for i, v in enumerate(sr[col]): ax.text(i, v + 80, fmt(v), ha="center", fontsize=9, weight="bold" if i == 0 else "normal")
    ax.set_xticks(range(3)); ax.set_xticklabels(labs, fontsize=7.8); ax.set_ylim(8000, 12000)
    ax.yaxis.set_major_formatter(lambda v, _: fmt(v)); ax.set_title(tit, fontsize=10, weight="bold")
fig.suptitle("Adenda 01: excluir del ajuste los pozos con arranque irregular (α = 100 en las tres variantes)", x=0.01, ha="left", fontsize=11, weight="bold", y=1.03)
fig.text(0.01, -0.06, "Eje cortado en 8000 m³. La decisión se tomó con los pliegues; el MAE de validación del diseño original ya se había visto (se declara en el informe). Fuente: ridge_sensibilidad_resumen.csv.", fontsize=7.5, color=MUTED)
guardar(fig, "validacion", "06_sensibilidad_adenda")

# --- F12 para la defensa: Ridge frente a la referencia en una lámina ---
FIG = os.environ.get("FIG_DEFENSA", f"{BASE}/informe/figuras")
m = pd.read_csv(f"{V}/ridge_validacion_metricas.csv").set_index("modelo")
fig, (ax, bx) = plt.subplots(1, 2, figsize=(12, 4.9), gridspec_kw=dict(width_ratios=[1.25, 1], wspace=0.3))
mets = [("mae_m3", "MAE"), ("mediana_error_absoluto_m3", "error absoluto\nmediano"), ("sesgo_medio_m3", "sesgo medio")]
x = np.arange(len(mets))
for k, (mod, col, lab, dx) in enumerate([("referencia_por_area (a)", REF, "referencia por área", -0.19), ("ridge (a)", RID, "Ridge (a)", 0.19)]):
    vals = [m.loc[mod, c_] for c_, _ in mets]
    ax.bar(x + dx, vals, width=0.36, color=col, label=lab)
    for i_, (xx, v) in enumerate(zip(x + dx, vals)): ax.text(xx, v + (300 if v >= 0 else -300), ("+" + fmt(v)) if (i_ == 2 and v > 0) else mx(v), ha="center", va="bottom" if v >= 0 else "top", fontsize=8.5)
ax.axhline(0, color=TEXT, lw=1); ax.set_xticks(x); ax.set_xticklabels([l for _, l in mets]); ax.set_ylabel("m³")
ax.yaxis.set_major_formatter(lambda v, _: mx(v)); ax.legend(frameon=False, fontsize=9, loc="upper right"); ax.set_ylim(-5000, 14500)
ax.set_title("Validación 2023 (232 pozos)", fontsize=10.5, weight="bold")
ax.text(0.5, -3900, "Ridge acierta mejor al pozo típico,\npero sobrestima 2023 en promedio", ha="center", fontsize=8.5, color=TEXT)
bx.hist(dif, bins=45, color="#cbb6ef", edgecolor="white", lw=0.4); bx.axvspan(lo, hi, color="#f1ebfb", zorder=0)
bx.axvline(0, color=TEXT, lw=1.3); bx.axvline(mae_r - mae_f, color=RID, lw=2)
bx.set_title(f"Bootstrap por PAD: +{fmt(mae_r - mae_f)} m³, IC 95 % [{mx(lo)}; +{fmt(hi)}]", fontsize=10.5, weight="bold")
bx.set_xlabel("MAE(Ridge) − MAE(referencia) (m³)"); bx.xaxis.set_major_formatter(lambda v, _: mx(v)); bx.set_yticks([])
bx.text(0.03, 0.97, "el intervalo contiene el 0:\nno hay diferencia significativa", transform=bx.transAxes, fontsize=8.8, color=TEXT, va="top", bbox=dict(fc="white", ec="#ddd", alpha=0.95))
fig.suptitle("Etapa 6: Ridge no mejora a la referencia por área en 2023", x=0.01, ha="left", fontsize=12.5, weight="bold", y=1.03)
os.makedirs(FIG, exist_ok=True); fig.savefig(f"{FIG}/F12_ridge_vs_referencia.png"); fig.savefig(f"{FIG}/F12_ridge_vs_referencia.svg"); plt.close(fig)
print(lo, hi, sob)
