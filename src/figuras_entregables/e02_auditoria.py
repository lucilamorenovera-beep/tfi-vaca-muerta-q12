"""Etapa 2: plausibilidad, faltantes por operadora, pre-2016 y pozos por año y operadora.
Solo variables de diseño y conteos: no usa la producción."""
import numpy as np, pandas as pd, matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from estilo import *
from comun import BASE, verificar, guardar, fmt, tabla
verificar("datos/originales/fractura.csv")
t = tabla()
f = pd.read_csv(f"{BASE}/datos/originales/fractura.csv", encoding="utf-8-sig")
f = f[(f.formacion_productiva == "vaca muerta") & f.idpozo.isin(t.idpozo)].copy()
# Reglas de la auditoría para quedarse con el registro de cada pozo (R-F1 a R-F4)
cols_dis = ["idpozo", "longitud_rama_horizontal_m", "cantidad_fracturas", "arena_bombeada_nacional_tn", "arena_bombeada_importada_tn",
            "agua_inyectada_m3", "presion_maxima_psi", "potencia_equipos_fractura_hp", "fecha_inicio_fractura", "fecha_fin_fractura"]
f = f.drop_duplicates(subset=cols_dis)                                     # R-F1
f = f.sort_values("fecha_data").drop_duplicates(["idpozo", "fecha_inicio_fractura"], keep="last")  # R-F2
fi = pd.to_datetime(f.fecha_inicio_fractura, errors="coerce"); ff = pd.to_datetime(f.fecha_fin_fractura, errors="coerce")
corte = pd.Timestamp("2026-10-30")                                          # R-F3: se ignoran fechas posteriores a la última carga
fi = fi.where(fi <= corte); ff = ff.where(ff <= corte)
f["ini"] = pd.concat([fi, ff], axis=1).min(axis=1)                          # la más temprana de las válidas
f = f.merge(t[["idpozo", "primer_mes", "particion", "operadora"]], on="idpozo")
lim = pd.PeriodIndex(f.primer_mes, freq="M") + 1
f = f[pd.PeriodIndex(f.ini, freq="M") <= lim]                              # R-F4
assert f.idpozo.is_unique and len(f) == len(t), (len(f), f.idpozo.duplicated().sum())
d = pd.DataFrame({"idpozo": f.idpozo, "particion": f.particion, "operadora": f.operadora,
                  "espaciado": f.longitud_rama_horizontal_m / f.cantidad_fracturas,
                  "arena_t_m": (f.arena_bombeada_nacional_tn + f.arena_bombeada_importada_tn) / f.longitud_rama_horizontal_m,
                  "agua_m3_m": f.agua_inyectada_m3 / f.longitud_rama_horizontal_m,
                  "presion": f.presion_maxima_psi, "potencia": f.potencia_equipos_fractura_hp})
# Control: los valores no marcados coinciden con la tabla
chk = d.merge(t[["idpozo", "arena_t_m", "presion_psi"]], on="idpozo", suffixes=("", "_t"))
ok = chk.arena_t_m_t.notna()
assert np.allclose(chk.arena_t_m[ok], chk.arena_t_m_t[ok], rtol=1e-3)
assert np.allclose(chk.presion[chk.presion_psi.notna()], chk.presion_psi[chk.presion_psi.notna()], rtol=1e-3)

paneles = [("espaciado", "Espaciado entre etapas (m)  ·  R-P3", 20, 300),
           ("arena_t_m", "Arena por metro de rama (t/m)  ·  R-P4", 0.3, 10),
           ("agua_m3_m", "Agua por metro de rama (m³/m)  ·  R-P5", 3, 100),
           ("presion", "Presión máxima (psi)  ·  R-P6", 5000, 20000),
           ("potencia", "Potencia de los equipos (hp)  ·  R-P7", 5000, 100000)]
fig, axs = plt.subplots(3, 2, figsize=(11.5, 9.6), gridspec_kw=dict(hspace=0.6, wspace=0.18))
resumen = []
for ax, (c, tit, lo, hi) in zip(axs.ravel(), paneles):
    v = d[c].astype(float); pos = v[v > 0]
    lo_p, hi_p = pos.quantile(0.0005), pos.max()
    bins = np.logspace(np.log10(min(lo_p, lo) * 0.7), np.log10(max(hi_p, hi) * 1.4), 60)
    ax.axvspan(lo, hi, color="#e8f6ef", zorder=0)
    fuera = (v < lo) | (v > hi) | (v <= 0)
    ax.hist(pos[~fuera[v > 0]], bins=bins, color=TR, zorder=2)
    ax.hist(pos[fuera[v > 0]], bins=bins, color=PR, zorder=3)
    out = pos[fuera[v > 0]]
    ax.plot(out, np.zeros(len(out)), ls="none", marker="^", ms=9, color=PR, clip_on=False, zorder=5, transform=ax.get_xaxis_transform())
    ax.set_xscale("log"); ax.set_title(tit, fontsize=10, weight="bold")
    ax.xaxis.set_major_formatter(lambda x, _: (f"{x:g}".replace(".", ",") if x < 1000 else fmt(x)))
    n0 = int((v <= 0).sum())
    txt = f"fuera de rango: {int(fuera.sum())} pozos" + (f"\n(incluye {n0} con valor 0)" if n0 else "")
    ax.text(0.98, 0.95, txt, transform=ax.transAxes, ha="right", va="top", fontsize=8.5, color="#c4501f",
            bbox=dict(fc="white", ec="#eee", lw=0.5))
    ax.set_ylabel("pozos", fontsize=8.5)
    resumen.append((c, int(fuera.sum())))
ax = axs.ravel()[-1]; ax.axis("off")
ax.add_patch(Rectangle((0.02, 0.62), 0.07, 0.1, transform=ax.transAxes, fc="#e8f6ef"))
ax.text(0.12, 0.67, "rango plausible (fijado antes de modelar)", transform=ax.transAxes, va="center", fontsize=9)
ax.add_patch(Rectangle((0.02, 0.45), 0.07, 0.1, transform=ax.transAxes, fc=TR))
ax.text(0.12, 0.5, "pozos dentro del rango", transform=ax.transAxes, va="center", fontsize=9)
ax.add_patch(Rectangle((0.02, 0.28), 0.07, 0.1, transform=ax.transAxes, fc=PR))
ax.text(0.12, 0.33, "pozos fuera de rango → valor faltante\n(el pozo se conserva)", transform=ax.transAxes, va="center", fontsize=9)
ax.text(0.02, 0.08, "Escala logarítmica en x. En potencia, el pico en 2000 hp\nes el valor que declaran Shell y O&G Developments.", transform=ax.transAxes, fontsize=8.3, color=MUTED)
fig.suptitle("Plausibilidad de las variables de diseño en los 1606 pozos de la población (valores antes de marcar)", x=0.01, ha="left", fontsize=11.5, weight="bold", y=0.94)
fig.text(0.01, 0.005, "Triángulos: posición de cada valor fuera de rango (los valores 0 no se pueden mostrar en escala logarítmica). Los conteos coinciden con 02_plausibilidad.csv. Fuente: fractura.csv con las reglas R-F1 a R-F4 (un registro por pozo, anterior a la producción).", fontsize=7.5, color=MUTED)
guardar(fig, "auditoria", "02_plausibilidad_histogramas")

# --- Faltantes por operadora ---
a = pd.read_csv(f"{BASE}/resultados/auditoria/02_pozos_auditoria.csv"); a = a[a.incluido]
marcas = [("etapas_marcado", "etapas"), ("arena_t_marcado", "arena"), ("agua_m3_marcado", "agua"),
          ("presion_psi_marcado", "presión"), ("potencia_hp_marcado", "potencia")]
g = a.groupby("operadora")[[m for m, _ in marcas]].sum().astype(int)
n = a.groupby("operadora").size(); g = g.loc[n.sort_values(ascending=False).index]
fig, ax = plt.subplots(figsize=(10, 7))
pct = g.div(n[g.index], axis=0) * 100
ax.imshow(pct.values, cmap="Oranges", vmin=0, vmax=100, aspect="auto")
for i in range(len(g)):
    for j in range(len(marcas)):
        k = g.iloc[i, j]
        if k: ax.text(j, i, f"{k}\n(" + ("< 1" if pct.iloc[i, j] < 1 else f"{pct.iloc[i, j]:.0f}") + " %)", ha="center", va="center", fontsize=8,
                      color="white" if pct.iloc[i, j] > 55 else TEXT)
        else: ax.text(j, i, "·", ha="center", va="center", fontsize=9, color="#bbb")
ax.set_xticks(range(len(marcas))); ax.set_xticklabels([l for _, l in marcas])
ax.set_yticks(range(len(g))); ax.set_yticklabels([f"{o} ({n[o]})" for o in g.index], fontsize=8)
ax.xaxis.tick_top(); ax.grid(False); [s.set_visible(False) for s in ax.spines.values()]
ax.set_title("Valores marcados como faltantes, por operadora y variable (pozos y % de los pozos de la operadora)", fontsize=11, weight="bold", pad=28, loc="left", x=-0.42)
fig.text(0.01, 0.02, f"Entre paréntesis en el eje: pozos de la operadora en la población. La potencia concentra {g['potencia_hp_marcado'].sum()} de los "
         f"{g.values.sum()} valores marcados, casi todos de dos operadoras. Fuente: 02_pozos_auditoria.csv.", fontsize=7.5, color=MUTED)
guardar(fig, "auditoria", "02_faltantes_por_operadora")

# --- Pre-2016 ---
pr = pd.read_csv(f"{BASE}/resultados/auditoria/02_pre2016.csv"); pr = pr[pr.anio0 <= 2022]
fig, (ax, bx) = plt.subplots(1, 2, figsize=(11, 4.3), gridspec_kw=dict(wspace=0.25))
col = ["#b9c6d6" if y < 2016 else TR for y in pr.anio0]
ax.bar(pr.anio0, pr.rama0_pct, color=col, width=0.65)
for y, v in zip(pr.anio0, pr.rama0_pct): ax.text(y, v + 1.5, f"{v:.0f}", ha="center", fontsize=8)
ax.set_title("Pozos con rama 0 (%)", fontsize=10.5, weight="bold"); ax.set_ylim(0, 105)
bx.bar(pr.anio0, pr.etapas_mediana, color=col, width=0.65)
for y, v in zip(pr.anio0, pr.etapas_mediana): bx.text(y, v + 0.6, f"{v:g}".replace(".", ","), ha="center", fontsize=8)
bx.set_title("Etapas de fractura (mediana)", fontsize=10.5, weight="bold")
for x_ in (ax, bx):
    x_.axvline(2015.5, color=TEXT, lw=1, ls="--"); x_.set_xticks(pr.anio0); x_.tick_params(axis="x", labelsize=8.5)
ax.text(2015.6, 98, "desde 2016 →", fontsize=8.5, color=TEXT)
fig.suptitle("Pozos petrolíferos de Vaca Muerta con fractura, por año de primera producción: antes de 2016 son otra población",
             x=0.01, ha="left", fontsize=11, weight="bold", y=1.02)
fig.text(0.01, -0.04, "Gris: excluidos por R-D4 (verticales o direccionales de la etapa exploratoria). Fuente: 02_pre2016.csv (tabla de la §6).", fontsize=7.5, color=MUTED)
guardar(fig, "auditoria", "02_pre2016")

# --- Pozos por año y operadora ---
grupos = [("YPF S.A.", "YPF", TR), ("VISTA", "Vista", "#1baf7a"), ("SHELL ARGENTINA S.A.", "Shell", "#eda100"),
          ("PAN AMERICAN ENERGY", "Pan American Energy", "#e87ba4")]
t["grupo"] = "Otras 12 operadoras"
for k, lab, _ in grupos: t.loc[t.operadora == k, "grupo"] = lab
orden = [l for _, l, _ in grupos] + ["Otras 12 operadoras"]; colores = [c for _, _, c in grupos] + ["#9aa6b5"]
ct = t.groupby(["anio_primera_produccion", "grupo"]).size().unstack(fill_value=0)[orden]
fig, ax = plt.subplots(figsize=(11, 4.8))
base = np.zeros(len(ct))
for gname, c in zip(orden, colores):
    ax.bar(ct.index, ct[gname], bottom=base, color=c, width=0.65, label=f"{gname} ({ct[gname].sum()})", edgecolor="white", lw=1)
    base += ct[gname].values
for y, tot, ypf in zip(ct.index, base, ct["YPF"]):
    ax.text(y, tot + 4, f"{int(tot)}", ha="center", fontsize=8.5, weight="bold")
    ax.text(y, ypf / 2, f"{ypf/tot*100:.0f} %", ha="center", fontsize=7.5, color="white")
ax.set_xticks(ct.index); ax.set_xticklabels([str(y) if y < 2025 else "2025\n(ene.–oct.)" for y in ct.index])
ax.set_ylabel("pozos"); ax.legend(frameon=False, fontsize=8.5, loc="upper left", bbox_to_anchor=(0.0, 0.86))
for x0, x1, lab in [(2015.6, 2022.4, "entrenamiento"), (2022.6, 2023.4, "validación"), (2023.6, 2025.4, "prueba")]:
    ax.annotate("", xy=(x0, 350), xytext=(x1, 350), arrowprops=dict(arrowstyle="-", color=MUTED))
    ax.text((x0 + x1) / 2, 356, lab, ha="center", fontsize=8.5, color=MUTED)
ax.set_ylim(0, 375)
ax.set_title("Pozos de la población por año de primera producción y operadora (en blanco, la participación de YPF)", fontsize=11, weight="bold")
fig.text(0.01, -0.03, "Solo conteos, sin producción. Fuente: tabla_pozos.csv (los mismos conteos que la §7.1).", fontsize=7.5, color=MUTED)
guardar(fig, "auditoria", "02_pozos_por_anio_y_operadora")
print(resumen); print(g.sum())
