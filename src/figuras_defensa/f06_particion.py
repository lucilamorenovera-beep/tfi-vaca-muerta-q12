import numpy as np, matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from estilo import *
from datos import tabla
t = tabla()
n = t.groupby("anio_primera_produccion").size().to_dict()
anios = list(range(2016, 2026))
part = {a: "entrenamiento" if a <= 2022 else "validacion" if a == 2023 else "prueba" for a in anios}

# Cifra del panel B: % de validación que comparte PAD con entrenamiento
d = t[t.particion != "prueba"].reset_index(drop=True)
rng = np.random.default_rng(2026); comp = []
for _ in range(200):
    val = rng.random(len(d)) < 232 / len(d)
    comp.append(d.pad[val].isin(set(d.pad[~val])).mean())
pct_alea = np.mean(comp) * 100
v = d[d.particion == "validacion"]; tr = d[d.particion == "entrenamiento"]
n_temp = v.pad.isin(set(tr.pad)).sum()

fig = plt.figure(figsize=(11, 8.6))
ax = fig.add_axes([0.03, 0.47, 0.94, 0.5]); ax.set_xlim(0, 10.6); ax.set_ylim(0, 6); ax.axis("off")
ax.text(0, 5.75, "A. Partición por año (la del TFI): se entrena con el pasado y se evalúa en el futuro",
        fontsize=12, weight="bold", color=TEXT)
x0, w = 0.55, 0.98
def fila(y, colores, textos=None, etiqueta="", h=0.62, size=8.5):
    ax.text(x0 - 0.08, y + h/2, etiqueta, ha="right", va="center", fontsize=9, color=TEXT)
    for i, a in enumerate(anios):
        c = colores.get(a)
        fc = c if c else "#f1f1ef"; ec = "white"
        ax.add_patch(Rectangle((x0 + i*w, y), w - 0.05, h, fc=fc, ec=ec, lw=1))
        if textos and a in textos:
            ax.text(x0 + i*w + (w-0.05)/2, y + h/2, textos[a], ha="center", va="center",
                    fontsize=size, color="white" if c else "#999", linespacing=1.2)
# años
for i, a in enumerate(anios):
    ax.text(x0 + i*w + (w-0.05)/2, 5.15, str(a), ha="center", fontsize=9.5, color=TEXT, weight="bold")
fila(4.25, {a: COLOR[part[a]] for a in anios}, {a: f"{n[a]}\npozos" for a in anios}, "Diseño", h=0.75)
ax.text(x0 + 3.5*w, 4.0, "Entrenamiento 2016–2022 (755)", ha="center", fontsize=9, color=TR, weight="bold")
ax.text(x0 + 7.47*w, 4.0, "Validación (232)", ha="center", fontsize=9, color="#11815a", weight="bold")
ax.text(x0 + 8.97*w, 4.0, "Prueba (619), cerrada", ha="center", fontsize=9, color="#c4501f", weight="bold")
# pliegues
LTR = "#86b6ef"
ax.text(0, 3.45, "Elección de hiperparámetros (solo dentro de 2016–2022)", fontsize=10, weight="bold", color=TEXT)
fila(2.7, {**{a: LTR for a in range(2016, 2021)}, 2021: VA}, {2021: "evalúa"}, "Pliegue 1")
fila(1.95, {**{a: LTR for a in range(2016, 2022)}, 2022: VA}, {2022: "evalúa"}, "Pliegue 2")
ax.text(x0 + 10*w + 0.05, 2.65, "MAE promedio\nde los dos\npliegues →\nhiperparámetro", fontsize=8, color=MUTED, va="center")
ax.text(0, 1.45, "Selección y prueba", fontsize=10, weight="bold", color=TEXT)
fila(0.7, {**{a: TR for a in range(2016, 2023)}, 2023: VA}, {2023: "elige\nmodelo"}, "Selección")
fila(0.0, {**{a: TR for a in range(2016, 2024)}, 2024: PR, 2025: PR}, {2024: "una\nsola vez", 2025: "una\nsola vez"}, "Prueba")
ax.text(x0 + 10*w + 0.05, 0.3, "reentrena con\n2016–2023", fontsize=8, color=MUTED, va="center")

# Panel B
bx = fig.add_axes([0.03, 0.02, 0.6, 0.40]); bx.axis("off")
bx.set_xlim(-0.6, 8.4); bx.set_ylim(-3, 33)
bx.text(-0.6, 32.3, "B. Partición aleatoria (train_test_split, M4 Parte 2): mezcla años y PAD",
        fontsize=12, weight="bold", color=TEXT)
rng2 = np.random.default_rng(7)
for i, a in enumerate(range(2016, 2024)):
    k = n[a]; val = rng2.random(k) < 232/987
    for j in range(k):
        cx = i + (j % 8) * 0.105; cy = (j // 8) * 0.95
        bx.add_patch(Rectangle((cx, cy), 0.085, 0.8, fc=VA if val[j] else TR, ec="none"))
    bx.text(i + 0.4, -1.6, str(a), ha="center", fontsize=9, color=TEXT)
bx.text(7.1, 30.2, "■ entrenamiento", color=TR, fontsize=9); bx.text(7.1, 28.4, "■ validación", color="#11815a", fontsize=9)

cx = fig.add_axes([0.66, 0.03, 0.32, 0.37]); cx.axis("off"); cx.set_xlim(0, 1); cx.set_ylim(0, 1)
cx.text(0, 0.97, "Por qué da resultados optimistas", fontsize=10.5, weight="bold", color=TEXT, va="top")
txt = [
 ("Mira el futuro.", "Entrena con pozos de 2023 para\n“predecir” pozos de 2016: la tecnología\nde fractura cambió (deriva, M2 bloque 5)."),
 ("Pozos vecinos de los dos lados.", f"Los pozos de un PAD están a metros y\nproducen de la misma roca. Con un sorteo,\nel {pct_alea:.0f} % de los pozos de validación tiene\nun vecino de PAD en entrenamiento; con\nla partición por año, solo {n_temp} de 232 (" + f"{n_temp/232*100:.1f}".replace(".", ",") + " %)."),
 ("No es la pregunta real.", "Quien planifica predice pozos que\ntodavía no existen."),
]
for (tit, cuerpo), y in zip(txt, [0.87, 0.6, 0.22]):
    cx.text(0, y, tit, fontsize=9.5, weight="bold", color=TEXT, va="top")
    cx.text(0, y - 0.06, cuerpo, fontsize=8.6, color=TEXT, va="top", linespacing=1.25)
cx.text(0, -0.04, f"Sorteo: 200 repeticiones, 23,5 % a validación,\nsemilla 2026. Partición temporal: etapa 4.", fontsize=7.5, color=MUTED)
guardar(fig, "F06_particion_temporal_vs_aleatoria")
print(pct_alea, n_temp)
