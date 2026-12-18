import pandas as pd, numpy as np, matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from estilo import *
from datos import BASE
p = pd.read_csv(f"{BASE}/resultados/tabla/04_verificacion_produccion.csv")
fig, axs = plt.subplots(2, 1, figsize=(11, 7.6), gridspec_kw=dict(hspace=0.75))
casos = [
 (161998, "Pozo 161998 (Vista, 2021, entrenamiento): fractura previa, primer mes con petróleo y refractura descartada",
  pd.Period("2020-12"), "fractura\n10/12/2020", None, "refractura 24/01/2026 →\nposterior a la producción,\nse descarta (R-F4)"),
 (164010, "Pozo 164010 (Shell, 2023, validación): mes sin declarar imputado (R-D6)",
  pd.Period("2022-07"), "fractura 19/07/2022\n(15 meses antes)", pd.Period("2024-09"), None),
]
for ax, (pid, tit, pfrac, lfrac, imp, refr) in zip(axs, casos):
    d = p[p.pozo == pid].copy(); d["per"] = pd.PeriodIndex(d.mes, freq="M")
    ini = d.per.min() - 2 if pid == 161998 else d.per.min() - 2
    meses = pd.period_range(ini, d.per.max() + 1, freq="M")
    x = {m: i for i, m in enumerate(meses)}
    prim = d[d.prod_pet > 0].per.min(); ventana = pd.period_range(prim, prim + 11, freq="M")
    ax.add_patch(Rectangle((x[ventana[0]] - 0.5, 0), 12, 10500, fc="#e6f0fb", ec="none", zorder=0))
    ax.text(x[ventana[0]] + 5.5, 10650, "ventana de Q12: 12 meses calendario desde el primer mes con petróleo (R-D1)",
            ha="center", fontsize=8.5, color=TR, weight="bold")
    vals = dict(zip(d.per, d.prod_pet))
    for m in meses:
        if m in vals:
            dentro = m in ventana
            ax.bar(x[m], vals[m], width=0.75, color=TR if dentro else "#b9c6d6", zorder=2)
    if imp is not None:
        v = (vals[imp - 1] + vals[imp + 1]) / 2
        ax.bar(x[imp], v, width=0.75, fc="white", ec=TR, hatch="////", lw=1, zorder=2)
        ax.annotate(f"sin fila en el portal\n(Shell no declaró 2024-09):\npromedio de los vecinos = {v:,.0f} m³".replace(",", "."),
                    xy=(x[imp], v + 200), xytext=(x[imp] - 8.2, 7900), fontsize=8, color=TEXT,
                    arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.8))
    ax.annotate(f"primer mes con\npetróleo ({prim}):\n{vals[prim]:,.0f} m³".replace(",", "."), xy=(x[prim], 300), xytext=((x[prim] - 1.0, 5200) if pid == 161998 else (x[prim] - 2.2, 6000)), fontsize=8, color=TEXT,
                arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.8), ha="center")
    q = sum(vals.get(m, 0) for m in ventana) + (((vals[imp - 1] + vals[imp + 1]) / 2) if imp is not None else 0)
    ax.text(len(meses) - 0.4, 8600, f"Q12 = {q:,.0f} m³".replace(",", "."), ha="right", fontsize=10.5, weight="bold", color=TEXT)
    ax.set_xticks(range(len(meses))); ax.set_xticklabels([str(m) for m in meses], rotation=60, fontsize=7.5)
    ax.set_ylim(0, 11200); ax.set_xlim(-1.2, len(meses) - 0.3); ax.set_ylabel("petróleo (m³/mes)")
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:,.0f}".replace(",", "."))
    ax.set_title(tit, fontsize=10.5, weight="bold", pad=14)
    # fractura (fuera del eje si es anterior)
    if pfrac in x:
        ax.axvline(x[pfrac], color=PR, lw=1.5, ls="--"); ax.text(x[pfrac] + 0.2, 9500, lfrac, color=PR, fontsize=8, va="top")
    else:
        ax.annotate(lfrac, xy=(-1.1, 4800), xytext=(-0.9, 4800), fontsize=8, color=PR, va="center",
                    arrowprops=dict(arrowstyle="<|-", color=PR, lw=1.2))
    if refr:
        ax.text(len(meses) - 0.4, 6900, refr, ha="right", va="top", fontsize=8, color=PR)
fig.text(0.01, 0.005, "Barras azules: meses que suman Q12. Gris: meses fuera de la ventana (con producción 0 o posteriores). Fuente: vm/resultados/tabla/04_verificacion_*.csv; Q12 coincide con tabla_pozos.csv.",
         fontsize=7.5, color=MUTED)
guardar(fig, "F04_linea_tiempo_de_un_pozo")
