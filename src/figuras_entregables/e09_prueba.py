"""
Etapa 9 — Figuras del entregable 09_prueba.md
TFI Vaca Muerta — Lucila Moreno (código generado con IA, Claude; ver declaración en 09_prueba.md)

No entrena ni predice nada: lee las tablas que dejó src/09_prueba.py en resultados/prueba/ y la
validación de la etapa 8, y dibuja:

  09_mae_por_periodo.png   MAE de los doce candidatos en validación 2023, prueba 2024 y prueba 2025
  09_p2_forma_b_vs_a.png   P2: formas (a) y (b) en todos los pozos y en ramas > 3143 m
  09_sesgo_por_anio.png    sesgo medio (predicho − observado) por año

Antes de leer, verifica que predicciones.csv tenga la huella registrada en 09_apertura.json.

Uso:  python src/figuras_entregables/e09_prueba.py     (desde vm/)
"""
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd

SRC = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("comun8", SRC / "08_comun.py")
c = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(c)
plt = c.plt
BASE = c.c7.BASE
PR = BASE / "resultados/prueba"
REF, SEC = "referencia_por_area (a)", "tabpfn (a)"

ap = json.loads((PR / "09_apertura.json").read_text(encoding="utf-8"))
assert ap["estado"] == "completada"
assert hashlib.sha256((PR / "predicciones.csv").read_bytes()).hexdigest() == ap["sha256_predicciones"]
print(f"[OK] predicciones.csv coincide con el sello de apertura ({ap['fecha_apertura']})")

met = pd.read_csv(PR / "09_metricas.csv")
val = pd.read_csv(BASE / "resultados/validacion/08_validacion_candidatos.csv").set_index("modelo")
p2 = pd.read_csv(PR / "09_p2_forma_b_vs_a.csv")


def ancho(m):
    return 2.6 if m in (REF, SEC) else 1.1


# ---- 1. MAE por período ----------------------------------------------------------------
fig, ax = plt.subplots(figsize=(8.6, 4.6))
x = [0, 1, 2]
for m in c.ORDEN:
    serie = [val.loc[m, "mae_m3"]] + [met.query("modelo == @m and periodo == @p")["mae_m3"].iat[0]
                                      for p in ("2024", "2025")]
    serie = np.array(serie) / 1000
    ax.plot(x, serie, color=c.color(m), lw=ancho(m), ls="--" if c.es_b(m) else "-",
            alpha=1 if m in (REF, SEC) else 0.55, marker="o", ms=4 if m in (REF, SEC) else 2.5)
    if m in (REF, SEC):
        ax.text(2.06, serie[-1], c.ETIQ[m], va="center", fontsize=8.5, color=c.color(m), fontweight="bold")
ax.axvline(0.5, color=c.GRIS, lw=0.8, ls=":")
ax.text(0.02, 0.97, "validación\n(modelos 2016–2022)", transform=ax.transAxes, va="top", fontsize=8, color=c.GRIS)
ax.text(0.40, 0.97, "prueba (modelos 2016–2023)", transform=ax.transAxes, va="top", fontsize=8, color=c.GRIS)
ax.set_xticks(x); ax.set_xticklabels(["2023\n(232 pozos)", "2024\n(292 pozos)", "2025\n(327 pozos)"])
ax.set_xlim(-0.2, 2.55)
ax.set_ylabel("MAE (miles de m³)")
ax.set_title("MAE de los doce candidatos por año (línea gruesa: principal y secundario; "
             "punteada: forma b)", loc="left", fontsize=9.5, color=c.TINTA)
c.estilo(ax); fig.tight_layout(); fig.savefig(PR / "09_mae_por_periodo.png", dpi=160); plt.close(fig)

# ---- 2. P2 ------------------------------------------------------------------------------
fig, axs = plt.subplots(1, 2, figsize=(12, 3.9))
for ax, sname in zip(axs, ["todos", f"rama > {c.UMBRAL_RAMA_LARGA} m"]):
    d = p2[p2["subconjunto"] == sname].reset_index(drop=True)
    for i, r in d.iterrows():
        col = c.color(r["modelo_b"])
        ax.bar(i - 0.18, r["mae_a_m3"] / 1000, width=0.34, color=col)
        ax.bar(i + 0.18, r["mae_b_m3"] / 1000, width=0.34, color=col, hatch="///", edgecolor="white", linewidth=0)
        ax.text(i - 0.18, r["mae_a_m3"] / 1000 + 0.2, f"{r['mae_a_m3']/1000:.1f}", ha="center", fontsize=7.5)
        ax.text(i + 0.18, r["mae_b_m3"] / 1000 + 0.2,
                f"{r['mae_b_m3']/1000:.1f}{'*' if r['significativa'] else ''}", ha="center", fontsize=7.5)
    ax.set_xticks(range(len(d)))
    ax.set_xticklabels([c.ETIQ[m].replace(" (a)", "") for m in d["modelo_b"]], fontsize=8)
    ax.set_ylabel("MAE prueba 2024–2025 (miles de m³)")
    ax.set_title(f"{'Todos los pozos' if sname == 'todos' else 'Ramas > 3143 m'} (n = {int(d['n_pozos'].iat[0])})"
                 f" · liso = (a), rayado = (b)\n* = (b) distinta de (a) según el bootstrap por PAD",
                 loc="left", fontsize=9, color=c.TINTA)
    c.estilo(ax)
fig.tight_layout(); fig.savefig(PR / "09_p2_forma_b_vs_a.png", dpi=160); plt.close(fig)

# ---- 3. Sesgo por año -------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(9.6, 4.0))
mods = c.ORDEN
w = 0.27
for j, (per, etiqueta) in enumerate([("2023", "2023 (validación)"), ("2024", "2024"), ("2025", "2025")]):
    vals = [(val.loc[m, "sesgo_medio_m3"] if per == "2023"
             else met.query("modelo == @m and periodo == @per")["sesgo_medio_m3"].iat[0]) / 1000 for m in mods]
    ax.bar(np.arange(len(mods)) + (j - 1) * w, vals, width=w, label=etiqueta,
           color=["#c9c8c2", "#7fa7d9", "#2a4f8a"][j])
ax.axhline(0, color=c.TINTA, lw=0.8)
ax.set_xticks(range(len(mods)))
ax.set_xticklabels([c.ETIQ[m].replace("Random Forest", "RF").replace("Referencia", "Ref.") for m in mods],
                   fontsize=7.5, rotation=30, ha="right")
ax.set_ylabel("Sesgo medio, predicho − observado\n(miles de m³)")
ax.set_title("Sesgo por año: arriba del 0 sobrestima, abajo subestima", loc="left", fontsize=9.5, color=c.TINTA)
ax.legend(frameon=False, fontsize=8, ncol=3)
c.estilo(ax); fig.tight_layout(); fig.savefig(PR / "09_sesgo_por_anio.png", dpi=160); plt.close(fig)
print(f"[OK] Figuras en {PR}")
