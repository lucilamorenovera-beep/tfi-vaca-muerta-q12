"""Etapa 1: cobertura temporal, faltantes por columna y distancia al vecino más cercano."""
import numpy as np, pandas as pd, matplotlib.pyplot as plt
from sklearn.neighbors import BallTree
from estilo import *
from comun import BASE, verificar, guardar, fmt
verificar("datos/originales/noconv.csv"); verificar("datos/originales/fractura.csv")
O = f"{BASE}/datos/originales"
p = pd.read_csv(f"{O}/noconv.csv", encoding="utf-8-sig",
                usecols=["anio", "mes", "idpozo", "formacion", "coordenadax", "coordenaday"])
f = pd.read_csv(f"{O}/fractura.csv", encoding="utf-8-sig")

# --- Cobertura temporal (cantidad de pozos, sin volúmenes) ---
p["per"] = pd.PeriodIndex.from_fields(year=p.anio, month=p.mes, freq="M")
todos = p.groupby("per").idpozo.nunique()
vm = p[p.formacion == "vaca muerta"].groupby("per").idpozo.nunique().reindex(todos.index, fill_value=0)
f["anio_ini"] = pd.to_datetime(f.fecha_inicio_fractura, errors="coerce").dt.year
fr_all = f.groupby("anio_ini").size(); fr_vm = f[f.formacion_productiva == "vaca muerta"].groupby("anio_ini").size()
fig, (ax, bx) = plt.subplots(2, 1, figsize=(11, 6.6), gridspec_kw=dict(hspace=0.45))
x = todos.index.to_timestamp()
ax.plot(x, todos.values, color="#9aa6b5", lw=1.6, label="todas las formaciones")
ax.plot(x, vm.values, color=TR, lw=2, label="Vaca Muerta")
ax.axvspan(pd.Timestamp("2016-01-01"), pd.Timestamp("2025-12-31"), color="#eef2f7", zorder=0)
ax.text(pd.Timestamp("2016-03-01"), todos.max() * 0.97, "población prevista en la propuesta: primera producción 2016–2025", fontsize=8, color=MUTED, va="top")
ax.set_title("Pozos con fila de producción declarada en cada mes (noconv.csv)", fontsize=10.5, weight="bold")
ax.set_ylabel("pozos"); ax.yaxis.set_major_formatter(lambda v, _: fmt(v)); ax.legend(frameon=False, fontsize=8.5, loc="center left")
ps = pd.Period("2024-09", "M")
ax.annotate("2024-09: caída puntual,\na revisar en la auditoría", xy=(ps.to_timestamp(), vm[ps]), xytext=(pd.Timestamp("2017-06-01"), vm.max() * 0.95),
            fontsize=8, color=TEXT, arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.8))
ax.text(x[-1], vm.values[-1], f"  {fmt(vm.values[-1])}", fontsize=8, color=TR, va="center")
ax.text(x[-1], todos.values[-1], f"  {fmt(todos.values[-1])}", fontsize=8, color=MUTED, va="center")
anios = range(2006, 2027)
w = 0.4
bx.bar([a - w/2 for a in anios], [fr_all.get(a, 0) for a in anios], width=w, color="#b9c6d6", label="todas las formaciones")
bx.bar([a + w/2 for a in anios], [fr_vm.get(a, 0) for a in anios], width=w, color=TR, label="Vaca Muerta")
bx.set_xticks(list(anios)); bx.tick_params(axis="x", labelsize=8, rotation=45)
bx.set_title("Registros de fractura por año de inicio (fractura.csv)", fontsize=10.5, weight="bold")
bx.set_ylabel("registros"); bx.legend(frameon=False, fontsize=8.5, loc="upper left")
fig.text(0.01, -0.01, "Solo cantidades de pozos y de registros, sin volúmenes de producción. " + (f"{int(f.anio_ini.isna().sum())} registros sin fecha de inicio válida no se grafican. " if f.anio_ini.isna().any() else "") + f"2026: datos hasta septiembre (producción) y hasta la carga del 30/10 (fractura).",
         fontsize=7.5, color=MUTED)
guardar(fig, "fuentes", "01_cobertura_temporal")

# --- Faltantes por columna usada ---
perf = pd.read_csv(f"{BASE}/documentacion/01_perfil_columnas.csv")
usadas = {"noconv.csv": ["idpozo", "anio", "mes", "prod_pet", "formacion", "cuenca", "tipopozo", "sub_tipo_recurso", "empresa",
                         "areapermisoconcesion", "coordenadax", "coordenaday", "tef", "tipoestado", "rectificado"],
          "fractura.csv": ["idpozo", "longitud_rama_horizontal_m", "cantidad_fracturas", "arena_bombeada_nacional_tn",
                           "arena_bombeada_importada_tn", "agua_inyectada_m3", "presion_maxima_psi", "potencia_equipos_fractura_hp",
                           "tipo_terminacion", "fecha_inicio_fractura", "fecha_fin_fractura", "formacion_productiva", "cuenca"]}
fig, axs = plt.subplots(1, 2, figsize=(11.5, 5.2), gridspec_kw=dict(wspace=0.75))
for ax, (arch, cols) in zip(axs, usadas.items()):
    d = perf[(perf.archivo == arch) & perf.columna.isin(cols)].set_index("columna").reindex(cols)[::-1]
    ax.barh(d.index, d.pct_nulos, color=[PR if v > 0 else TR for v in d.pct_nulos], height=0.6)
    for i, (c, r) in enumerate(d.iterrows()):
        ax.text(r.pct_nulos + 0.15, i, f"{r.pct_nulos:.2f} % ({fmt(r.nulos)})".replace(".", ",", 1) if r.pct_nulos > 0 else "0", va="center", fontsize=7.8, color=TEXT)
    ax.set_title(f"{arch}", fontsize=10.5, weight="bold"); ax.tick_params(axis="y", labelsize=8)
    ax.set_xlabel("% de filas vacías"); ax.grid(axis="x", color="#e3e3e0"); ax.grid(axis="y", visible=False)
    ax.set_xlim(0, max(3, d.pct_nulos.max() * 1.6)); ax.xaxis.set_major_formatter(lambda v, _: f"{v:.1f}".replace(".", ","))
fig.suptitle("Valores vacíos en las columnas que se van a usar (sobre todo el archivo)", x=0.01, ha="left", fontsize=11.5, weight="bold")
fig.text(0.01, -0.03, "Fuente: 01_perfil_columnas.csv. Un vacío no es el único problema de calidad: los valores imposibles (por ejemplo, rama 0 o presiones absurdas) se tratan en la auditoría (etapa 2).",
         fontsize=7.5, color=MUTED)
guardar(fig, "fuentes", "01_faltantes_columnas")

# --- Distancia al vecino más cercano (PAD) ---
vmp = p[p.formacion == "vaca muerta"]; vmf = f[f.formacion_productiva == "vaca muerta"]
r = vmf.groupby("idpozo").longitud_rama_horizontal_m.max()
ids = set(vmp.idpozo) & set(r[r > 0].index)
c = vmp[vmp.idpozo.isin(ids)].groupby("idpozo")[["coordenadax", "coordenaday"]].first()
X = np.radians(c[["coordenaday", "coordenadax"]].values)
dist, _ = BallTree(X, metric="haversine").query(X, k=2); dm = dist[:, 1] * 6371000
fig, ax = plt.subplots(figsize=(10.5, 4.6))
bins = np.logspace(0, np.log10(max(dm.max(), 10)) + 0.05, 45)
ax.hist(dm.clip(min=1), bins=bins, color=TR, edgecolor="white", lw=0.5)
ax.set_xscale("log")
for v, lab in [(25, "25 m"), (50, "50 m")]:
    ax.axvline(v, color=TEXT, lw=1.2, ls="--")
    ax.text(v * 1.08, ax.get_ylim()[1] * 0.92, lab, fontsize=8.5, color=TEXT)
ax.yaxis.set_major_formatter(lambda v, _: fmt(v)); ax.set_xlabel("distancia al pozo más cercano (m, escala logarítmica)"); ax.set_ylabel("pozos")
ax.xaxis.set_major_formatter(lambda v, _: fmt(v))
ax.set_title(f"Distancia entre bocas de pozo: {fmt(len(c))} pozos horizontales de Vaca Muerta con fractura y producción", fontsize=11, weight="bold")
ax.text(0.99, 0.6, f"mediana: {np.median(dm):.0f} m\n{(dm < 25).mean()*100:.0f} % a menos de 25 m\n{(dm < 50).mean()*100:.0f} % a menos de 50 m".replace(".", ","),
        transform=ax.transAxes, ha="right", fontsize=9.5, color=TEXT, bbox=dict(fc="white", ec="#ddd"))
fig.text(0.01, -0.03, "Los pozos de un PAD salen de la misma locación: sus bocas quedan a pocos metros, aunque las ramas se separen cientos de metros bajo tierra. Distancias menores que 1 m se grafican en 1 m.",
         fontsize=7.5, color=MUTED)
guardar(fig, "fuentes", "01_vecino_mas_cercano")
print("01:", len(c), np.median(dm), (dm < 25).mean(), int(f.anio_ini.isna().sum()), vm.iloc[-1], todos.iloc[-1])
