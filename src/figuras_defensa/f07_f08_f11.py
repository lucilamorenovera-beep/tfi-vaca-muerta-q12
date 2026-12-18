import pandas as pd, numpy as np, matplotlib.pyplot as plt
from estilo import *
from datos import tabla, BASE
fmt = lambda v: f"{v:,.0f}".replace(",", ".")
t = tabla()

# ---------- F07 mapa ----------
fig, axs = plt.subplots(1, 3, figsize=(12, 5.2), sharex=True, sharey=True, gridspec_kw=dict(wspace=0.06))
parts = [("entrenamiento", "Entrenamiento 2016–2022"), ("validacion", "Validación 2023"), ("prueba", "Prueba 2024–2025")]
for ax, (p, tit) in zip(axs, parts):
    ax.scatter(t.x_lon, t.y_lat, s=5, color="#dcdcd8", lw=0)
    s = t[t.particion == p]
    ax.scatter(s.x_lon, s.y_lat, s=7, color=COLOR[p], lw=0, alpha=0.85)
    ax.set_aspect(1 / np.cos(np.radians(38.3))); ax.grid(False)
    ax.set_title(f"{tit}\n{len(s)} pozos · {s.pad.nunique()} PAD · {s.area.nunique()} áreas", fontsize=10, weight="bold")
    ax.tick_params(labelsize=7.5)
axs[0].set_ylabel("latitud"); [a.set_xlabel("longitud") for a in axs]
# escala 10 km
km = 10 / (111.32 * np.cos(np.radians(38.3)))
x0, y0 = t.x_lon.min() + 0.03, t.y_lat.min() + 0.05
axs[0].plot([x0, x0 + km], [y0, y0], color=TEXT, lw=2); axs[0].text(x0 + km/2, y0 + 0.03, "10 km", ha="center", fontsize=8)
fig.suptitle("Dónde están los pozos: coordenadas de boca de pozo por partición (en gris, todos los pozos)", x=0.01, ha="left", fontsize=11.5, weight="bold", y=1.0)
fig.text(0.01, -0.02, "Cada punto es un pozo; los pozos de un mismo PAD se superponen porque están a metros. Solo coordenadas, sin producción. Fuente: tabla_pozos.csv.",
         fontsize=7.5, color=MUTED)
guardar(fig, "F07_mapa_pozos_por_particion")

# ---------- F08 medianas con n ----------
d = t[t.particion != "prueba"]
anios = list(range(2016, 2024))
vars_ = [("q12_m3", "Q12 (m³)"), ("rama_m", "Rama (m)"), ("arena_t", "Arena total (t)"), ("q12_por_m", "Q12 por metro de rama (m³/m)")]
g = d.groupby("anio_primera_produccion")
fig = plt.figure(figsize=(11, 9))
gs = fig.add_gridspec(3, 2, height_ratios=[0.55, 1, 1], hspace=0.5, wspace=0.22, top=0.92, bottom=0.07)
ax0 = fig.add_subplot(gs[0, :])
axs = np.array([[None, None], [fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1])], [fig.add_subplot(gs[2, 0]), fig.add_subplot(gs[2, 1])]], dtype=object)
nn = g.size().reindex(anios); ypf = g.apply(lambda s: (s.operadora.str.contains("YPF")).mean() * 100).reindex(anios)
ax0.bar(anios, nn.values, color=[TR] * 7 + [VA], width=0.6)
for a, v, y in zip(anios, nn.values, ypf.values):
    ax0.text(a, v + 5, f"{v}", ha="center", fontsize=9, weight="bold", color=TEXT)
ax0.set_title("Pozos por año (n) — cuántos pozos respaldan cada mediana", fontsize=10.5, weight="bold")
ax0.set_ylim(0, 270); ax0.set_xticks(anios)
for ax, (c, tit) in zip(axs[1:].ravel(), vars_):
    med = g[c].median().reindex(anios); q1 = g[c].quantile(.25).reindex(anios); q3 = g[c].quantile(.75).reindex(anios)
    ax.axvspan(2022.5, 2023.5, color="#eef7f2", zorder=0)
    ax.fill_between(anios, q1, q3, color="#cde2fb", lw=0)
    ax.plot(anios[:-1], med[:-1], color=TR, lw=2, marker="o", ms=5)
    ax.plot(anios[-2:], med[-2:], color=TR, lw=2, ls=":")
    ax.plot([2023], [med[2023]], marker="o", ms=6, color=VA)
    ax.set_title(tit, fontsize=10.5, weight="bold"); ax.set_xticks(anios); ax.tick_params(labelsize=8)
    ax.yaxis.set_major_formatter(lambda v, _: ("0" if v == 0 else fmt(v)) if (v >= 100 or v == 0) else f"{v:.1f}".replace(".", ","))
    ax.set_ylim(0, None)
axs[1, 0].text(2023, axs[1, 0].get_ylim()[1] * 0.96, "validación", ha="center", fontsize=8, color="#11815a")
fig.suptitle("Deriva tecnológica 2016–2023: mediana (línea) y rango intercuartil (banda) por año de primera producción",
             x=0.01, ha="left", fontsize=11.5, weight="bold", y=0.98)
fig.text(0.01, 0.005, "La rama y la arena crecen casi todos los años; Q12 por metro sube hasta 2020 y baja después. Sin pozos de prueba. Fuente: tabla_pozos.csv (2016–2023).",
         fontsize=7.5, color=MUTED)
guardar(fig, "F08_medianas_por_anio_con_n")

# ---------- F11 referencia: dispersión por área ----------
ref = pd.read_csv(f"{BASE}/resultados/validacion/referencia.csv")
tr = t[t.particion == "entrenamiento"]
cnt = tr.area.value_counts(); propias = cnt[cnt >= 5].index
med = tr[tr.area.isin(propias)].groupby("area").q12_m3.median().sort_values()
areas = list(med.index)
fig, ax = plt.subplots(figsize=(11.5, 7.2))
for i, a in enumerate(areas):
    s = tr[tr.area == a].q12_m3
    ax.scatter(s, np.full(len(s), i) + np.random.default_rng(i).uniform(-0.18, 0.18, len(s)), s=10, color="#86b6ef", lw=0, zorder=2)
    v = ref[ref.area == a]
    ax.scatter(v.observado_q12_m3, np.full(len(v), i) + np.random.default_rng(100 + i).uniform(-0.18, 0.18, len(v)),
               s=16, facecolor="none", edgecolor=VA, lw=1.1, zorder=3)
    ax.plot([med[a]] * 2, [i - 0.33, i + 0.33], color=TEXT, lw=2.5, zorder=4)
mg = 32612.05
ax.axvline(mg, color=PR, lw=1, ls="--", zorder=1)
ax.text(mg, len(areas) - 0.35, " mediana general de entrenamiento (respaldo): 32.612 m³", color="#c4501f", fontsize=8, va="bottom")
ax.set_yticks(range(len(areas)))
ax.set_yticklabels([f"{a.title()} (n={cnt[a]})" for a in areas], fontsize=8)
ax.xaxis.set_major_formatter(lambda v, _: fmt(v)); ax.set_xlabel("Q12 (m³)")
ax.grid(axis="x", color="#e3e3e0"); ax.grid(axis="y", visible=False)
ax.set_ylim(-0.7, len(areas) + 0.2)
ax.scatter([], [], s=10, color="#86b6ef", label="pozo de entrenamiento 2016–2022")
ax.scatter([], [], s=16, facecolor="none", edgecolor=VA, label="pozo de validación 2023 (observado)")
ax.plot([], [], color=TEXT, lw=2.5, label="mediana del área = predicción de la referencia")
ax.legend(loc="lower right", fontsize=8.5, frameon=True, framealpha=0.95, edgecolor="#ddd")
ax.set_title(f"Referencia por área (etapa 5): una sola predicción por área frente a la dispersión real ({len(areas)} áreas con ≥ 5 pozos de entrenamiento)",
             fontsize=11, weight="bold", loc="left", x=-0.3)
nres = int((~ref.area.isin(propias)).sum())
fig.text(0.01, -0.03, f"Dentro de un área, Q12 varía varias veces entre pozos: la mediana no puede seguir esa variación. Junto con la deriva entre años, explica el R² ≈ 0 en validación (−0,033). "
         f"{nres} pozos de validación caen en áreas sin mediana propia y usan el respaldo.\nFuente: tabla_pozos.csv (entrenamiento) y vm/resultados/validacion/referencia.csv.", fontsize=7.5, color=MUTED)
guardar(fig, "F11_referencia_dispersion_por_area")
print(len(areas), nres, len(ref))
