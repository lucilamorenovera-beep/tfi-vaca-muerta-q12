import matplotlib.pyplot as plt
from estilo import *
fig, ax = lienzo(12, 6.4, 12, 6.4)
ax.text(0, 6.15, "Qué se sabe en cada momento de la vida del pozo: variables permitidas y prohibidas (diseño congelado)",
        fontsize=12, weight="bold", color=TEXT)
y = 3.2
ax.plot([0.3, 11.7], [y, y], color="#9aa6b5", lw=2, zorder=1)
hitos = [(0.9, "Perforación"), (2.9, "Fractura\n(terminación)"), (5.0, "Momento de\nla predicción"),
         (8.2, "Meses 1 a 12\nde producción"), (10.9, "Q12 conocido\n(un año después)")]
for x, lab in hitos:
    star = lab.startswith("Momento")
    ax.scatter([x], [y], s=260 if star else 90, marker="*" if star else "o",
               color=PR if star else "#5a6b82", zorder=3, edgecolor="white", lw=1.5)
    ax.text(x, y - 0.32, lab, ha="center", va="top", fontsize=9, color=PR if star else TEXT,
            weight="bold" if star else "normal")
ax.axvspan(5.0, 11.7, ymin=0.38, ymax=0.62, color="#fdeee6", zorder=0)
ax.text(5.25, y + 0.42, "zona prohibida: aún no ocurrió", ha="left", fontsize=8.5, color="#c4501f")
# permitidas
caja(ax, 0.3, 4.15, 4.9, 1.55,
     "Permitidas (se conocen al terminar el pozo)\n"
     "• ubicación: coordenadas, área\n• operadora, tipo de terminación, año\n"
     "• diseño: rama, etapas, arena, agua, presión\n• intensidades por metro de rama",
     fc="#e8f6ef", ec=VA, size=8.8, ha="left")
flecha(ax, 2.75, 4.15, 3.6, y + 0.12, color=VA)
# prohibidas
caja(ax, 6.0, 4.15, 5.7, 1.55,
     "Prohibidas (fuga de información)\n"
     "• producción de cualquier mes, días efectivos\n• sistema de extracción, estado del pozo\n"
     "• agua producida\n• refracturas posteriores a la producción (R-F4)",
     fc="#fdeee6", ec=PR, size=8.8, ha="left")
flecha(ax, 8.8, 4.15, 8.2, y + 0.12, color=PR)
# excluida
caja(ax, 0.3, 0.25, 5.4, 1.15,
     "Permitida pero excluida (decisión de la etapa 3)\n• potencia: falta en 151 pozos, concentrados en Shell\n  y O&G Developments; imputarla sería inventar el dato",
     fc="#f4f4f2", ec="#9aa6b5", size=8.5, ha="left")
caja(ax, 6.0, 0.25, 5.7, 1.15,
     "Por qué importa\nSi el modelo usa algo que no existe al momento de\npredecir, el error medido es mejor que el error real.",
     fc="white", ec="#9aa6b5", size=8.5, ha="left")
guardar(fig, "F05_que_se_sabe_cuando")
