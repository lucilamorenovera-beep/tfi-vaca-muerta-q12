import numpy as np, matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Ellipse
from estilo import *
fig, ax = lienzo(12, 6.6, 12, 6.6)
ax.text(0, 6.35, "Esquema de un pozo horizontal fracturado (no a escala)", fontsize=12.5, weight="bold", color=TEXT)
# capas
ax.add_patch(Rectangle((0, 5.2), 12, 0.12, fc="#b9a37e", ec="none"))
ax.text(0.1, 5.42, "superficie", fontsize=8.5, color=MUTED)
ax.add_patch(Rectangle((0, 2.2), 12, 2.95, fc="#f3efe7", ec="none"))
ax.text(11.9, 3.7, "rocas de arriba", fontsize=8.5, color=MUTED, ha="right")
ax.add_patch(Rectangle((0, 1.0), 12, 1.2, fc="#e2d9c6", ec="none"))
ax.text(11.9, 1.6, "formación\nVaca Muerta\n(roca muy\npoco permeable)", fontsize=8.2, color="#6b5a3a", ha="right", va="center", weight="bold")
ax.add_patch(Rectangle((0, 0.4), 12, 0.6, fc="#f3efe7", ec="none"))
# pozos del mismo PAD
for dx, alpha, y_r in [(0, 1, 1.55), (0.25, 0.35, 1.8)]:
    x0 = 1.5 + dx
    t = np.linspace(0, np.pi/2, 50); r = 1.2
    xs = np.r_[x0, x0, x0 + r - r*np.cos(t), 10.6]; ys = np.r_[5.2, y_r + r, y_r + r - r*np.sin(t), y_r]
    ax.plot(xs, ys, color="#333", lw=3 if alpha == 1 else 2, alpha=alpha, solid_capstyle="round")
ax.add_patch(Rectangle((1.2, 5.32), 0.8, 0.22, fc="#5a6b82", ec="none"))
ax.annotate("PAD: varios pozos desde la misma locación,\na metros en superficie (agrupamiento < 50 m)",
            xy=(1.6, 5.55), xytext=(2.4, 5.75), fontsize=8.5, color=TEXT, arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.8))
# etapas de fractura
xs_e = np.linspace(3.2, 10.3, 14)
for i, xe in enumerate(xs_e):
    ax.add_patch(Ellipse((xe, 1.55), 0.18, 0.95, fc="#f5b48f", ec=PR, lw=0.8, alpha=0.9))
    for k in range(5):
        ax.scatter(xe + np.random.default_rng(i*10+k).uniform(-0.05, 0.05), 1.55 + (k - 2) * 0.14, s=4, color="#7a5b2e", zorder=4)
# llave de rama
ax.annotate("", xy=(2.75, 0.62), xytext=(10.6, 0.62), arrowprops=dict(arrowstyle="<->", color=TR, lw=1.3))
ax.text(6.7, 0.48, "rama horizontal (tramo perforado dentro de Vaca Muerta)", fontsize=9, color=TR, ha="center", va="top", weight="bold")
# llamadas
def nota(xy, xyt, tit, cuerpo):
    ax.annotate("", xy=xy, xytext=(xyt[0] + 0.4, xyt[1] - 0.95), arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.8))
    ax.text(xyt[0], xyt[1] + 0.05, tit, fontsize=9.2, weight="bold", color=TEXT, va="bottom")
    ax.text(xyt[0], xyt[1], cuerpo, fontsize=8.3, color=TEXT, va="top", linespacing=1.3)
nota((5.08, 2.0), (4.3, 4.65), "Etapa de fractura",
     "La rama se fractura por tramos: se\nbombea agua con arena a presión y se\nabren fisuras en la roca.")
nota((8.42, 1.7), (7.9, 4.65), "Arena de sostén (agente de sostén)",
     "Granos que quedan dentro de las fisuras\ny las mantienen abiertas para que fluya\nel petróleo.")
ax.text(0.1, -0.05, "Medianas de los pozos de 2022 (auditoría): rama 2581 m · 40 etapas · 9308 t de arena. "
        "Unidades de la fuente: rama en m, arena en t, agua en m³, presión en psi.", fontsize=7.8, color=MUTED)
ax.set_ylim(-0.25, 6.6)
guardar(fig, "F01_esquema_pozo_horizontal")
