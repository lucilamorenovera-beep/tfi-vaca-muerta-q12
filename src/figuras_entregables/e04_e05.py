"""Etapas 4 y 5: pozos por PAD, Q12 frente a rama, correlación de entradas, error de la referencia y MAE por área.
Los Q12 de prueba se borran al leer la tabla."""
import numpy as np, pandas as pd, matplotlib.pyplot as plt
from estilo import *
from comun import BASE, guardar, fmt, tabla
t = tabla()

# --- Pozos por PAD ---
tam = t.groupby("pad").size().value_counts().sort_index()
fig, ax = plt.subplots(figsize=(9.5, 4.2))
ax.bar(tam.index, tam.values, color=TR, width=0.65)
for k, v in tam.items(): ax.text(k, v + 2, str(v), ha="center", fontsize=9)
ax.set_xticks(tam.index); ax.set_xlabel("pozos en el PAD"); ax.set_ylabel("cantidad de PAD")
ax.set_title(f"Tamaño de los PAD aproximados: {t.pad.nunique()} PAD sobre {len(t)} pozos (enlace simple a menos de 50 m)", fontsize=11, weight="bold")
fig.text(0.01, -0.04, "Solo coordenadas de boca de pozo, sin producción. Coincide con la tabla de la §5.2. Fuente: tabla_pozos.csv.", fontsize=7.5, color=MUTED)
guardar(fig, "tabla", "04_pozos_por_pad")

# --- Q12 frente a rama (2016–2023) ---
d = t[t.particion != "prueba"]
fig, axs = plt.subplots(1, 2, figsize=(11.5, 4.9), gridspec_kw=dict(wspace=0.25))
for ax, (c, lab) in zip(axs, [("q12_m3", "Q12 (m³)"), ("q12_por_m", "Q12 por metro de rama (m³/m)")]):
    for p, col in [("entrenamiento", TR), ("validacion", VA)]:
        s = d[d.particion == p]
        ax.scatter(s.rama_m, s[c], s=9, color=col, alpha=0.55, lw=0, label=f"{'entrenamiento 2016–2022' if p == 'entrenamiento' else 'validación 2023'} ({len(s)})")
    bins = np.arange(1000, 4600, 250); mid = (bins[:-1] + bins[1:]) / 2
    g = d.groupby(pd.cut(d.rama_m, bins), observed=False)[c]
    med = g.median(); nn = g.size()
    ok = nn.values >= 15
    ax.plot(mid[ok], med.values[ok], color=TEXT, lw=2, marker="o", ms=4, label="mediana por tramo de 250 m (≥ 15 pozos)")
    ax.axvline(3143, color=PR, lw=1, ls="--")
    ax.set_xlabel("rama (m)"); ax.set_title(lab, fontsize=10.5, weight="bold")
    ax.xaxis.set_major_formatter(lambda v, _: fmt(v)); ax.yaxis.set_major_formatter(lambda v, _: fmt(v))
axs[0].text(3180, axs[0].get_ylim()[1] * 0.95, "3143 m\n(p95 entren.)", color="#c4501f", fontsize=8, va="top")
axs[0].legend(frameon=False, fontsize=8, loc="upper left")
r1 = d[["rama_m", "q12_m3"]].corr(method="spearman").iloc[0, 1]; r2 = d[["rama_m", "q12_por_m"]].corr(method="spearman").iloc[0, 1]
fig.suptitle("Q12 crece con la rama; Q12 por metro casi no depende de ella (2016–2023)", x=0.01, ha="left", fontsize=11.5, weight="bold", y=1.0)
fig.text(0.01, -0.04, "Correlación de Spearman con la rama: Q12 " + f"{r1:.2f}".replace(".", ",") + "; Q12 por metro " + f"{abs(r2):.2f}".replace(".", ",") + ". Sin pozos de prueba. Es la relación que motiva la forma (b) del objetivo (P2).",
         fontsize=7.5, color=MUTED)
guardar(fig, "exploracion", "04_q12_vs_rama")

# --- Correlación de las entradas numéricas (solo entrenamiento) ---
num = [("x_lon", "longitud"), ("y_lat", "latitud"), ("rama_m", "rama"), ("etapas", "etapas"), ("arena_t", "arena"),
       ("agua_m3", "agua"), ("presion_psi", "presión"), ("etapas_por_1000m", "etapas/1000 m"), ("arena_t_m", "arena/m"),
       ("agua_m3_m", "agua/m"), ("anio_primera_produccion", "año")]
tr = t[t.particion == "entrenamiento"]
cm = tr[[c for c, _ in num]].corr(method="pearson")
fig, ax = plt.subplots(figsize=(8.6, 7.4))
from matplotlib.colors import LinearSegmentedColormap
cmap = LinearSegmentedColormap.from_list("div", ["#c4501f", "#f7f7f5", TR])
im = ax.imshow(cm.values, cmap=cmap, vmin=-1, vmax=1)
for i in range(len(num)):
    for j in range(len(num)):
        v = cm.iloc[i, j]
        ax.text(j, i, f"{v:.2f}".replace(".", ",").replace("-", "−"), ha="center", va="center", fontsize=7.5,
                color="white" if abs(v) > 0.7 else TEXT)
ax.set_xticks(range(len(num))); ax.set_xticklabels([l for _, l in num], rotation=45, ha="right", fontsize=8.5)
ax.set_yticks(range(len(num))); ax.set_yticklabels([l for _, l in num], fontsize=8.5)
ax.grid(False); [s.set_visible(False) for s in ax.spines.values()]
cb = fig.colorbar(im, ax=ax, shrink=0.75); cb.ax.tick_params(labelsize=8)
ax.set_title("Correlación (Pearson) entre las 11 entradas numéricas, entrenamiento 2016–2022", fontsize=11, weight="bold", loc="left", x=-0.22)
fig.text(0.01, 0.0, "Rama, etapas, arena y agua crecen juntas (y con el año): son variables muy correlacionadas (colinealidad). Es el caso en que la regularización\nde Ridge estabiliza los coeficientes (M4, regularización). Sin valores faltantes imputados: cada par usa los pozos con ambos datos.",
         fontsize=7.5, color=MUTED)
guardar(fig, "exploracion", "04_correlacion_entradas")

# --- Etapa 5: error de la referencia ---
ref = pd.read_csv(f"{BASE}/resultados/validacion/referencia.csv")
assert (ref.particion == "validacion").all() and len(ref) == 232
ref["err"] = ref.prediccion_q12_m3 - ref.observado_q12_m3
cnt = t[t.particion == "entrenamiento"].area.value_counts()
ref["respaldo"] = ref.area.map(cnt).fillna(0) < 5
fig, ax = plt.subplots(figsize=(10.5, 4.4))
bins = np.arange(-70000, 50001, 5000)
ax.hist([ref.err[~ref.respaldo], ref.err[ref.respaldo]], bins=bins, stacked=True, color=[TR, "#eda100"],
        label=[f"mediana del área ({(~ref.respaldo).sum()} pozos)", f"respaldo: mediana general ({ref.respaldo.sum()} pozos)"], edgecolor="white", lw=0.6)
ax.axvline(0, color=TEXT, lw=1); ax.axvline(ref.err.mean(), color=PR, lw=1.5, ls="--")
ax.set_ylim(0, 46)
ax.text(ref.err.mean() - 3000, 43.5, f"sesgo medio: {fmt(ref.err.mean())} m³".replace("-", "−"), color="#c4501f", ha="right", fontsize=9)
ax.text(32000, 20, "la referencia\nsobrestima →", fontsize=8.5, color=MUTED); ax.text(-48000, 20, "← la referencia\nsubestima", fontsize=8.5, color=MUTED)
ax.set_xlabel("error = predicción − observado (m³)"); ax.set_ylabel("pozos de validación")
ax.xaxis.set_major_formatter(lambda v, _: fmt(v).replace("-", "−")); ax.legend(frameon=False, fontsize=8.5, loc="upper left", bbox_to_anchor=(0, 0.78))
ax.set_title(f"Referencia por área en validación 2023: distribución del error (MAE {fmt(ref.err.abs().mean())} m³)", fontsize=11, weight="bold")
fig.text(0.01, -0.04, f"Errores fuera de −70.000 a 50.000 m³: {int(((ref.err < -70000) | (ref.err > 50000)).sum())}. Fuente: resultados/validacion/referencia.csv.", fontsize=7.5, color=MUTED)
guardar(fig, "validacion", "05_error_histograma")

# --- MAE por área ---
ref["grupo"] = np.where(ref.respaldo, "Respaldo (áreas con < 5 pozos de entren.)", ref.area.str.title())
g = ref.groupby("grupo").agg(mae=("err", lambda e: e.abs().mean()), n=("err", "size"), sesgo=("err", "mean"))
g = g.sort_values("mae")
fig, ax = plt.subplots(figsize=(10.5, 6.2))
cols = ["#eda100" if k.startswith("Respaldo") else TR for k in g.index]
ax.barh(range(len(g)), g.mae, color=cols, height=0.62)
for i, (k, r) in enumerate(g.iterrows()):
    ax.text(r.mae + 300, i, f"{fmt(r.mae)}  (n={int(r.n)}, sesgo {fmt(r.sesgo)})".replace("-", "−"), va="center", fontsize=7.8)
ax.axvline(ref.err.abs().mean(), color=TEXT, lw=1, ls="--")
ax.text(ref.err.abs().mean() + 300, len(g) - 0.4, f"MAE total {fmt(ref.err.abs().mean())}", fontsize=8.5)
ax.set_yticks(range(len(g))); ax.set_yticklabels([f"{k} " for k in g.index], fontsize=8.3)
ax.set_xlabel("MAE en validación 2023 (m³)"); ax.xaxis.set_major_formatter(lambda v, _: fmt(v))
ax.grid(axis="x", color="#e3e3e0"); ax.grid(axis="y", visible=False); ax.set_xlim(0, g.mae.max() * 1.45)
ax.set_title("Error absoluto medio de la referencia por área (validación 2023)", fontsize=11, weight="bold")
fig.text(0.01, -0.03, "Con pocos pozos por área, el MAE de cada barra es muy variable: sirve para ver dónde se concentra el error, no para comparar áreas entre sí. Fuente: referencia.csv.",
         fontsize=7.5, color=MUTED)
guardar(fig, "validacion", "05_mae_por_area")
print(tam.to_dict(), round(r1, 3), round(r2, 3), ref.err.mean(), ref.err.abs().mean(), ref.respaldo.sum(), len(g))
