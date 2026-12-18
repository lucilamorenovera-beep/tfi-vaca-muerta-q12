"""Etapa 3 (anexo gráfico): diagrama del pipeline común del diseño congelado (§6.2) y la adenda 01."""
import matplotlib.pyplot as plt
from estilo import *
from comun import guardar
fig, ax = lienzo(12.3, 7.4, 12.3, 7.4)
ax.text(0, 7.15, "Pipeline común de los modelos (diseño congelado §6.2 y adenda 01): qué aprende cada paso con .fit()", fontsize=12, weight="bold", color=TEXT)
# entrada
caja(ax, 0.1, 5.7, 2.6, 1.05, "Pozos de entrenamiento\ndel ajuste (2016–2022;\nen los pliegues,\n2016–2020 o 2016–2021)", fc="#e6f0fb", ec=TR, size=8.3)
caja(ax, 0.1, 4.2, 2.6, 1.1, "Adenda 01: los pozos con\narranque_irregular se excluyen\nsolo del ajuste (se siguen\nevaluando)", fc="#fff8e6", ec="#eda100", size=8.1)
flecha(ax, 1.4, 5.7, 1.4, 5.3)
caja(ax, 3.2, 4.85, 2.4, 1.4, "Selección de entradas\npor nombre\n11 numéricas + 3 categóricas\n(assert contra columnas\nprohibidas)", size=8.3)
flecha(ax, 2.7, 4.75, 3.2, 5.4)
# rama numérica
caja(ax, 6.2, 5.85, 2.4, 0.95, "Numéricas: imputación\npor mediana", size=8.5)
caja(ax, 9.2, 5.85, 2.6, 0.95, "StandardScaler\n(solo Ridge)", size=8.5)
# rama categórica
caja(ax, 6.2, 4.2, 2.4, 0.95, "Categóricas: «otras» si\n< 10 pozos de entrenamiento", size=8.3)
caja(ax, 9.2, 4.2, 2.6, 0.95, "One-hot\n(área, operadora, terminación)", size=8.5)
flecha(ax, 5.6, 5.7, 6.2, 6.3); flecha(ax, 5.6, 5.3, 6.2, 4.7)
flecha(ax, 8.6, 6.32, 9.2, 6.32); flecha(ax, 8.6, 4.67, 9.2, 4.67)
# modelo
caja(ax, 6.2, 2.45, 5.6, 1.0, "Modelo: Ridge · Random Forest · LightGBM\nobjetivo log(Q12) (forma a) o log(Q12 / rama) (forma b)", fc="#e6f0fb", ec=TR, size=8.8, weight="bold")
ax.plot([11.8, 12.1, 12.1], [6.32, 6.32, 2.95], color="#5a6b82", lw=1.3); flecha(ax, 12.1, 2.95, 11.8, 2.95); flecha(ax, 10.5, 4.2, 10.5, 3.45)
caja(ax, 6.2, 0.85, 5.6, 1.0, "Predicción en m³: Q̂12 = exp(predicción)   (forma a)\nQ̂12 = exp(predicción) × rama   (forma b)", size=8.8)
flecha(ax, 9.0, 2.45, 9.0, 1.85)
# qué aprende
ax.text(0.1, 3.55, "Qué aprende cada paso en .fit() (solo con entrenamiento)", fontsize=10, weight="bold", color=TEXT)
items = ["imputación: la mediana de cada variable numérica",
         "StandardScaler: la media y el desvío de cada variable",
         "«otras»: qué categorías tienen 10 pozos o más",
         "one-hot: la lista de columnas (una por categoría)",
         "modelo: coeficientes (Ridge) o árboles (RF, LightGBM)"]
for i, s in enumerate(items):
    ax.text(0.15, 3.15 - i * 0.37, "• " + s, fontsize=8.6, color=TEXT)
caja(ax, 0.1, 0.2, 5.6, 0.95, ".predict() sobre validación o prueba solo aplica lo aprendido:\nninguna mediana, escala o categoría se recalcula con esos pozos.",
     fc="#e8f6ef", ec=VA, size=8.5)
guardar(fig, "diseno", "03_pipeline")
