"""
Figuras del entregable de la etapa 7 y figura de defensa F13
TFI Vaca Muerta — Lucila Moreno (código generado con IA, Claude)

Lee solo resultados de validación ya calculados (random_forest*, lightgbm*, 07_*, referencia y
Ridge). No entrena nada y no lee la tabla de pozos: no hay datos de prueba en ninguna figura.

Uso:  python src/figuras_entregables/e07_arboles.py      (desde la carpeta vm/)
"""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

_spec = importlib.util.spec_from_file_location(
    "comun", Path(__file__).resolve().parents[1] / "07_comun.py")
c = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(c)
plt = c.plt
OUT, FIG = c.OUT, c.BASE / "informe/figuras"
FIG.mkdir(parents=True, exist_ok=True)
MODELOS = [c.REF, c.RIDGE, "random_forest (a)", "lightgbm (a)"]

# 1. MAE por subconjunto
sub = pd.read_csv(OUT / "07_validacion_subconjuntos.csv")
grupos = ["todos", f"rama <= {c.UMBRAL_RAMA_LARGA} m", f"rama > {c.UMBRAL_RAMA_LARGA} m",
          "YPF", "resto de operadoras"]
etq_g = ["Todos (232)", "Rama ≤ 3143 m (196)", "Rama > 3143 m (36)", "YPF (130)", "Resto (102)"]
fig, ax = plt.subplots(figsize=(9, 3.9))
w = 0.2
for j, mod in enumerate(MODELOS):
    v = [sub[(sub.subconjunto == g) & (sub.modelo == mod)].iloc[0] for g in grupos]
    x = np.arange(len(grupos)) + (j - 1.5) * w
    ax.bar(x, [r.mae_m3 / 1000 for r in v], width=w, color=c.COLORES[mod], label=c.ETIQ[mod],
           yerr=[r.mae_desvio_semillas_m3 / 1000 for r in v], error_kw={"lw": 0.8, "ecolor": c.TINTA})
ax.set_xticks(range(len(grupos))); ax.set_xticklabels(etq_g, fontsize=8.5)
ax.set_ylabel("MAE validación 2023 (miles de m³)")
ax.set_title("MAE por subconjunto (árboles: promedio de 5 semillas; barrita = desvío entre semillas)",
             loc="left", fontsize=9.5, color=c.TINTA)
ax.legend(frameon=False, ncol=4, fontsize=8, loc="upper left"); ax.set_ylim(0, 19); c.estilo(ax)
fig.tight_layout(); fig.savefig(OUT / "07_mae_por_subconjunto.png", dpi=160); plt.close(fig)

# 2. Entrenamiento frente a validación (sobreajuste)
fig, ax = plt.subplots(figsize=(6.4, 3.6))
filas = [("ridge (a)", None)]
for k, (pref, mod) in enumerate([("random_forest", "random_forest (a)"), ("lightgbm", "lightgbm (a)")]):
    d = pd.read_csv(OUT / f"{pref}_entrenamiento_vs_validacion.csv")
    for i, (col, etq, alfa) in enumerate([("entrenamiento_mae_m3", "entrenamiento 2016–2022", 0.45),
                                          ("validacion_mae_m3", "validación 2023", 1.0)]):
        ax.bar(k * 2.6 + i, d[col].mean() / 1000, color=c.COLORES[mod], alpha=alfa, width=0.9)
        ax.text(k * 2.6 + i, d[col].mean() / 1000 + 0.2, f"{d[col].mean()/1000:.1f}",
                ha="center", fontsize=8, color=c.TINTA)
# Ridge: cifras de la etapa 6 (ridge_resumen.json: entrenamiento 8.164 m³, validación 11.272 m³)
ax.bar(5.2, 8.164, color=c.AZUL, alpha=0.45, width=0.9); ax.bar(6.2, 11.272, color=c.AZUL, width=0.9)
ax.text(5.2, 8.364, "8.2", ha="center", fontsize=8, color=c.TINTA)
ax.text(6.2, 11.472, "11.3", ha="center", fontsize=8, color=c.TINTA)
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=c.GRIS, alpha=0.45, label="pozos de ajuste 2016–2022"),
                   Patch(color=c.GRIS, label="validación 2023")], frameon=False, loc="upper left", fontsize=8)
ax.set_xticks([0.5, 3.1, 5.7]); ax.set_xticklabels(["Random Forest (a)", "LightGBM (a)", "Ridge (a)"])
ax.set_ylabel("MAE (miles de m³)"); ax.set_ylim(0, 14)
ax.set_title("Error en los pozos de ajuste frente a validación 2023", loc="left", fontsize=9.5,
             color=c.TINTA); c.estilo(ax)
fig.tight_layout(); fig.savefig(OUT / "07_entrenamiento_vs_validacion.png", dpi=160); plt.close(fig)

# 3. F13: árboles y extrapolación en rama (defensa)
curva = pd.read_csv(OUT / "random_forest_curva_rama.csv").merge(
    pd.read_csv(OUT / "lightgbm_curva_rama.csv").drop(columns=[c.RIDGE]), on="rama_m")
rama_max = 4477.0
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.axvspan(rama_max, 5000, color="#f1f0eb", zorder=0)
for mod in [c.RIDGE, "random_forest (a)", "lightgbm (a)"]:
    ax.plot(curva["rama_m"], curva[mod] / 1000, color=c.COLORES[mod], lw=2, label=c.ETIQ[mod])
ax.axvline(rama_max, color=c.GRIS, lw=1, ls="--")
ax.axvline(c.UMBRAL_RAMA_LARGA, color=c.GRIS, lw=0.8, ls=":")
f = lambda m, r: float(curva.loc[curva.rama_m == r, m].iloc[0]) / 1000
ax.annotate(f"Ridge sigue la tendencia:\n{f(c.RIDGE, 5000):.0f} mil m³ a 5000 m", (5000, f(c.RIDGE, 5000)),
            (3650, 95), fontsize=8, color=c.AZUL, arrowprops={"arrowstyle": "-", "color": c.AZUL, "lw": 0.7})
ax.annotate(f"LightGBM queda plano:\n{f('lightgbm (a)', 4500):.0f} mil m³ desde ~4250 m",
            (4700, f("lightgbm (a)", 4700)), (4520, 40), fontsize=8, color=c.VIOLETA,
            arrowprops={"arrowstyle": "-", "color": c.VIOLETA, "lw": 0.7})
ax.text(rama_max + 30, 22, "fuera del rango\nde entrenamiento", fontsize=8, color=c.TINTA)
ax.text(c.UMBRAL_RAMA_LARGA - 40, 22, "P95 de entrenamiento\n3143 m (15,5 % de validación\ny 36,7 % de prueba por encima)",
        fontsize=7.5, color=c.TINTA, ha="right")
ax.set_xlabel("Longitud de rama (m)"); ax.set_ylabel("Q12 predicho (miles de m³)")
ax.set_title("Los árboles no extrapolan: un pozo típico de 2022 con la rama cada vez más larga\n"
             "(intensidades por metro fijas; árboles = promedio de 5 semillas)", loc="left", fontsize=10,
             color=c.TINTA)
ax.legend(frameon=False, loc="upper left"); c.estilo(ax)
fig.tight_layout()
for ext in ("png", "svg"):
    fig.savefig(FIG / f"F13_arboles_no_extrapolan.{ext}", dpi=200)
plt.close(fig)
print("[OK] 07_mae_por_subconjunto.png, 07_entrenamiento_vs_validacion.png, F13_arboles_no_extrapolan")
