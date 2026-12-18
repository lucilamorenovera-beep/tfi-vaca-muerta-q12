import pandas as pd, numpy as np, matplotlib.pyplot as plt
from estilo import *
from datos import tabla, BASE
fmt = lambda v: f"{v:,.0f}".replace(",", ".")

# ---------- F03 embudo ----------
e = pd.read_csv(f"{BASE}/resultados/auditoria/02_embudo.csv")
inicio = int(e.pozos.iloc[0]); pasos = e.iloc[1:-1]; final = int(e.pozos.iloc[-1])
fig, ax = plt.subplots(figsize=(11, 5.6))
rest = inicio; filas = [("Pozos de Vaca Muerta con petróleo", inicio, 0)]
for _, r in pasos.iterrows():
    rest -= int(r.pozos); filas.append((r.paso.replace("– ", ""), rest, int(r.pozos)))
assert rest == final
for i, (lab, quedan, sale) in enumerate(filas):
    y = len(filas) - 1 - i
    ax.barh(y, quedan, height=0.62, color=TR if i == len(filas) - 1 else "#86b6ef")
    if sale: ax.barh(y, sale, left=quedan, height=0.62, color="#f3c3ad")
    ax.text(-60, y, lab if i == 0 else "sin " + lab[0].lower() + lab[1:] if False else lab, ha="right", va="center", fontsize=8.8, color=TEXT)
    ax.text(quedan - 40, y, fmt(quedan), ha="right", va="center", fontsize=8.5, color="white", weight="bold")
    if sale: ax.text(quedan + sale + 30, y, f"−{fmt(sale)}", va="center", fontsize=8.5, color="#c4501f")
ax.set_xlim(0, inicio * 1.08); ax.set_yticks([]); ax.grid(False); ax.spines["left"].set_visible(False)
ax.xaxis.set_major_formatter(lambda v, _: fmt(v)); ax.set_xlabel("pozos")
ax.set_title("Auditoría (etapa 2): de 3193 pozos a la población de 1606, con la regla de cada corte", fontsize=11.5, weight="bold", pad=10, loc="left", x=-0.62)
fig.text(0.01, -0.02, "Azul: pozos que quedan tras cada regla. Salmón: pozos que esa regla excluye. Las reglas se fijaron antes de modelar. Fuente: vm/resultados/auditoria/02_embudo.csv.",
         fontsize=7.5, color=MUTED)
fig.subplots_adjust(left=0.42)
guardar(fig, "F03_embudo_auditoria")

# ---------- F09 rama por partición ----------
t = tabla()
anios = list(range(2016, 2026))
fig, (ax, bx) = plt.subplots(1, 2, figsize=(11.5, 5), gridspec_kw=dict(width_ratios=[2.3, 1], wspace=0.28))
datos = [t.loc[t.anio_primera_produccion == a, "rama_m"].values for a in anios]
bp = ax.boxplot(datos, positions=range(len(anios)), widths=0.55, patch_artist=True, showfliers=True,
                medianprops=dict(color="white", lw=2), whiskerprops=dict(color="#888"), capprops=dict(color="#888"),
                flierprops=dict(marker="o", ms=2.5, mfc="#aaa", mec="none"))
for patch, a in zip(bp["boxes"], anios):
    p = "entrenamiento" if a <= 2022 else "validacion" if a == 2023 else "prueba"
    patch.set(facecolor=COLOR[p], edgecolor="none")
ax.axhline(3143, color=TEXT, lw=1, ls="--")
ax.annotate("3143 m = percentil 95 de entrenamiento\n(umbral de «rama larga», fijado en la etapa 3)", xy=(0.6, 3143), xytext=(-0.4, 4450), fontsize=8, color=TEXT, arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.8))
ax.set_xticks(range(len(anios))); ax.set_xticklabels(anios)
ax.set_ylabel("rama horizontal (m)"); ax.yaxis.set_major_formatter(lambda v, _: fmt(v))
ax.set_title("Longitud de rama por año de primera producción", fontsize=11, weight="bold")
for x, lab, c in [(3, "entrenamiento", TR), (7, "validación", "#11815a"), (8.5, "prueba", "#c4501f")]:
    ax.text(x, 5250, lab, ha="center", fontsize=9, color=c, weight="bold")
ax.set_ylim(0, 5450)
parts = [("entrenamiento", "Entrenamiento\n2016–2022"), ("validacion", "Validación\n2023"), ("prueba", "Prueba\n2024–2025")]
pct = [(t[t.particion == p].rama_m > 3143).mean() * 100 for p, _ in parts]
nn = [(t[t.particion == p].rama_m > 3143).sum() for p, _ in parts]
tot = [(t.particion == p).sum() for p, _ in parts]
bx.bar(range(3), pct, color=[COLOR[p] for p, _ in parts], width=0.6)
for i, (v, k, n) in enumerate(zip(pct, nn, tot)):
    bx.text(i, v + 1, f"{v:.1f} %".replace(".", ","), ha="center", fontsize=10, weight="bold", color=TEXT)
    bx.text(i, v + 4.3, f"{k} de {n}", ha="center", fontsize=8, color=MUTED)
bx.set_xticks(range(3)); bx.set_xticklabels([l for _, l in parts], fontsize=8.5)
bx.set_ylim(0, 46); bx.set_ylabel("% de pozos con rama > 3143 m")
bx.set_title("Pozos más largos que casi\ntodo el entrenamiento", fontsize=11, weight="bold")
fig.text(0.01, -0.04, "Solo variables de diseño (se conocen al terminar el pozo): no usa la producción de 2024–2025. Motiva la pregunta P2 (objetivo por metro de rama). Fuente: tabla_pozos.csv.",
         fontsize=7.5, color=MUTED)
guardar(fig, "F09_rama_por_particion")

# ---------- F10 conciliación ----------
r = pd.read_csv(f"{BASE}/resultados/tabla/04_reconciliacion_1550.csv")
n_d2 = ((r.en == "solo TFI") & r.motivo.str.contains("R-D2")).sum()
n_d6 = ((r.en == "solo TFI") & r.motivo.str.contains("R-D6")).sum()
sp = r[r.en == "solo preliminar"]; n_sp = len(sp)
prelim = 1550; comun = prelim - n_sp; final = comun + n_d2 + n_d6
assert final == 1606, final
pasos = [("Conjunto preliminar\n(propuesta)", prelim, 0, "total"),
         (f"Excluidos ahora por\nla auditoría", -n_sp, prelim, "neg"),
         ("En los dos\nconjuntos", comun, 0, "sub"),
         ("Tipo de pozo del\nprimer mes (R-D2)", n_d2, comun, "pos"),
         ("Un mes sin declarar,\nimputado (R-D6)", n_d6, comun + n_d2, "pos"),
         ("Población del TFI", final, 0, "total")]
fig, ax = plt.subplots(figsize=(10.5, 4.8))
col = {"total": TR, "sub": "#86b6ef", "neg": "#e8835a", "pos": VA}
for i, (lab, v, base, k) in enumerate(pasos):
    if k == "neg": ax.bar(i, -v, bottom=base + v, color=col[k], width=0.6)
    elif k in ("pos",): ax.bar(i, v, bottom=base, color=col[k], width=0.6)
    else: ax.bar(i, v, color=col[k], width=0.6)
    top = base if k == "neg" else (base + v if k == "pos" else v)
    txt = fmt(v) if k in ("total", "sub") else (f"−{-v}" if k == "neg" else f"+{v}")
    ax.text(i, top + 6, txt, ha="center", fontsize=10, weight="bold", color=TEXT)
ax.set_ylim(1480, 1625); ax.set_xticks(range(len(pasos))); ax.set_xticklabels([p[0] for p in pasos], fontsize=8.5)
ax.yaxis.set_major_formatter(lambda v, _: fmt(v)); ax.set_ylabel("pozos (eje cortado en 1480)")
det = ", ".join(f"{(sp.motivo.str.contains(k)).sum()} {d}" for k, d in [("petrol", "no petrolíferos"), ("posterior", "con fractura posterior"), ("500", "con rama < 500 m")])
ax.set_title("Conciliación (etapa 4): por qué la población pasó de 1550 a 1606 pozos", fontsize=11.5, weight="bold")
fig.text(0.01, -0.06, f"Excluidos por la auditoría: {det}. Ningún pozo cambia de año. Fuente: vm/resultados/tabla/04_reconciliacion_1550.csv.",
         fontsize=7.5, color=MUTED)
guardar(fig, "F10_conciliacion_1550_1606")
print(n_d2, n_d6, n_sp, det, pct, nn)
