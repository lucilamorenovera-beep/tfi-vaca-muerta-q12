import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
for f in fm.findSystemFonts():
    if "Inter" in f: fm.fontManager.addfont(f)
mpl.rcParams.update({
    "font.family": "Inter", "font.size": 10, "axes.spines.top": False,
    "axes.spines.right": False, "axes.edgecolor": "#333", "axes.titlesize": 11,
    "axes.titlelocation": "left", "axes.grid": True, "axes.grid.axis": "y",
    "grid.color": "#e3e3e0", "grid.linewidth": 0.8, "axes.axisbelow": True,
    "figure.facecolor": "white", "savefig.dpi": 200, "savefig.bbox": "tight",
})
TR, VA, PR = "#2a78d6", "#1baf7a", "#eb6834"   # entrenamiento, validación, prueba
TEXT, MUTED, GRIS = "#222", "#666", "#e9e9e6"
COLOR = {"entrenamiento": TR, "validacion": VA, "prueba": PR}
import os
from datos import BASE
OUT = os.environ.get("FIG_OUT", f"{BASE}/informe/figuras")
def guardar(fig, nombre):
    os.makedirs(OUT, exist_ok=True)
    fig.savefig(f"{OUT}/{nombre}.png"); fig.savefig(f"{OUT}/{nombre}.svg"); plt.close(fig)
def caja(ax, x, y, w, h, texto, fc="#eef2f7", ec="#5a6b82", size=9, weight="normal", color=TEXT, ha="center"):
    from matplotlib.patches import FancyBboxPatch
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.12",
                                fc=fc, ec=ec, lw=1.1))
    tx = x + w/2 if ha == "center" else x + 0.15
    ax.text(tx, y + h/2, texto, ha=ha, va="center", fontsize=size, weight=weight, color=color, linespacing=1.35)
def flecha(ax, x0, y0, x1, y1, color="#5a6b82", lw=1.3, ls="-"):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                arrowprops=dict(arrowstyle="-|>", color=color, lw=lw, ls=ls, shrinkA=0, shrinkB=0))
def lienzo(w, h, xmax, ymax):
    fig, ax = plt.subplots(figsize=(w, h)); ax.set_xlim(0, xmax); ax.set_ylim(0, ymax)
    ax.axis("off"); return fig, ax
