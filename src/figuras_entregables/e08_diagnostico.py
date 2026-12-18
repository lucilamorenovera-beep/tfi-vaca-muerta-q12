"""
Figura del diagnóstico de fuentes adicionales (etapa 8, §7.3 de 08_seleccion.md)
TFI Vaca Muerta — Lucila Moreno (código generado con IA, Claude)

Recalcula las cifras del diagnóstico que hizo OpenCode (Hy4) el 19/11/2026 a partir de la tabla
de pozos (huella verificada; los Q12 de 2024–2025 se borran al leer), del archivo de trayectorias
de la Secretaría de Energía y de los CSV de resultados/diagnostico/. De la prueba solo se usa si el
pozo tiene trayectoria (cobertura), nunca su Q12.

Uso:  python src/figuras_entregables/e08_diagnostico.py      (desde la carpeta vm/)
Salida: resultados/diagnostico/08_diagnostico_fuentes.png y 08_diagnostico_resumen.json
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parent))
import estilo as e  # noqa: E402
import comun as c   # noqa: E402

plt = c.plt
import logging  # noqa: E402
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
plt.rcParams["font.family"] = ["Inter", "DejaVu Sans"]   # Inter no está en la computadora de trabajo
BASE = Path(c.BASE)
DIAG = BASE / "resultados/diagnostico"
TRAY = BASE.parents[1] / "trayectorias-de-pozo-vaca-muerta.csv"

t = c.tabla()
huella_tray = hashlib.sha256(TRAY.read_bytes()).hexdigest()
tr = pd.read_csv(TRAY, usecols=lambda col: col not in ("geometria", "geojson"))
tr1 = tr.drop_duplicates("idpo")          # un solo idpo tiene más de una unidad de navegación
m = t.merge(tr1, left_on="idpozo", right_on="idpo", how="left")
m["tiene"] = m.idpo.notna()

cob = (m.groupby("particion").tiene.mean() * 100).round(1)
pr = m[m.particion == "prueba"]
cob_op = {}
for etq, patron in [("YPF", "YPF"), ("Pan American", "PAN AMERICAN"), ("Shell", "SHELL")]:
    s = pr[pr.operadora.str.contains(patron, case=False)]
    cob_op[etq] = (int(s.tiene.sum()), int(len(s)))

d = m[(m.particion != "prueba") & m.unidad_intervalo_navegacion.notna()]
por_unidad = d.groupby("unidad_intervalo_navegacion").q12_por_m.agg(["median", "count"])

val = t[t.particion == "validacion"]
v = pd.read_csv(DIAG / "08_vecino_mas_cercano.csv")
vv = v[v.particion == "validacion"]
vc = vv[vv.completo_antes.astype(bool)]
mv = m[(m.particion == "validacion") & m.pnl_tvd.notna()]
pp = pd.read_csv(DIAG / "08_pad_previos.csv")
mr = pd.read_csv(DIAG / "08_madres_residuos.csv").merge(pp, on="idpozo")
ref = pd.read_csv(BASE / "resultados/validacion/referencia.csv")[["idpozo", "prediccion_q12_m3", "observado_q12_m3"]]
piso = {}
for k in ("estricto", "amplio"):
    x = pd.read_csv(DIAG / f"08_piso_pad_{k}.csv")
    x = x[x.particion == "validacion"].merge(ref, on="idpozo")
    piso[k] = {"n": int(len(x)), "mae_piso": float(x.err.abs().mean()),
               "mae_referencia": float((x.prediccion_q12_m3 - x.observado_q12_m3).abs().mean())}

rho = {
    "rama vs Q12 (validación)": spearmanr(val.rama_m, val.q12_m3).correlation,
    "rama vs Q12/m (validación)": spearmanr(val.rama_m, val.q12_por_m).correlation,
    "Q12/m del vecino vs Q12/m (validación, sin corte)": spearmanr(vv.qm_vecino, vv.qm).correlation,
    "Q12/m del vecino vs Q12/m (validación, con corte)": spearmanr(vc.qm_vecino, vc.qm).correlation,
    "TVD de navegación vs Q12/m (validación)": spearmanr(mv.pnl_tvd, mv.q12_por_m).correlation,
    "TVD de navegación vs Q12/m (2016–2023)": spearmanr(d.pnl_tvd, d.q12_por_m).correlation,
    "pozos previos del PAD vs residuo de la referencia (a)": spearmanr(mr.previos_pad, mr["referencia (a)"]).correlation,
}

# ---------- figura ----------
fig, axs = plt.subplots(1, 3, figsize=(12.5, 4.0), gridspec_kw={"width_ratios": [1.1, 1, 1.35]})

ax = axs[0]
parts = ["entrenamiento", "validacion", "prueba"]
etq = ["Entrenamiento\n2016–2022", "Validación\n2023", "Prueba\n2024–2025"]
ax.bar(range(3), [cob[p] for p in parts], color=[e.COLOR[p] for p in parts], width=0.65)
for i, p in enumerate(parts):
    ax.text(i, cob[p] + 2, f"{cob[p]:.1f} %".replace(".", ","), ha="center", fontsize=9)
ax.set_xticks(range(3)); ax.set_xticklabels(etq, fontsize=8.5); ax.set_ylim(0, 112)
ax.set_ylabel("% de pozos con trayectoria")
ax.set_title("a. Cobertura de las trayectorias")
txt = "Prueba por operadora:\n" + "\n".join(f"{k}: {a}/{b}" for k, (a, b) in cob_op.items())
ax.text(2, 46, txt, ha="center", va="bottom", fontsize=7.8, color=e.MUTED)

ax = axs[1]
uni = [1.0, 2.0]
datos = [d.loc[d.unidad_intervalo_navegacion == u, "q12_por_m"].dropna() for u in uni]
bp = ax.boxplot(datos, widths=0.55, patch_artist=True, showfliers=False,
                medianprops={"color": e.TEXT, "lw": 1.6})
for b in bp["boxes"]:
    b.set(facecolor="#dfe9f6", edgecolor="#5a6b82")
for i, s in enumerate(datos):
    ax.text(i + 1.3, s.median(), f"mediana {s.median():.1f}".replace(".", ","), va="center", ha="left", fontsize=8)
ax.set_xlim(0.5, 2.95)
ax.set_xticks([1, 2]); ax.set_xticklabels([f"Unidad 1\n({len(datos[0])} pozos)", f"Unidad 2\n({len(datos[1])} pozos)"], fontsize=8.5)
ax.set_ylabel("Q12 por metro (m³/m), 2016–2023")
ax.set_title("b. Q12/m por unidad de navegación")

ax = axs[2]
claves = ["rama vs Q12 (validación)", "rama vs Q12/m (validación)",
          "Q12/m del vecino vs Q12/m (validación, sin corte)",
          "Q12/m del vecino vs Q12/m (validación, con corte)",
          "TVD de navegación vs Q12/m (validación)",
          "pozos previos del PAD vs residuo de la referencia (a)"]
nombres = ["Rama → Q12", "Rama → Q12/m", "Vecino → Q12/m\n(sin corte, 232)", "Vecino → Q12/m\n(con corte, 186)",
           f"TVD navegación → Q12/m\n({len(mv)} pozos)", "Previos del PAD →\nresiduo referencia"]
vals = [rho[k] for k in claves]
cols = ["#9aa5b1", "#9aa5b1", e.VA, e.VA, e.TR, "#c9a227"]
y = np.arange(len(vals))[::-1]
ax.barh(y, vals, color=cols, height=0.62)
for yi, val_ in zip(y, vals):
    ax.text(val_ + (0.01 if val_ >= 0 else -0.01), yi, f"{val_:+.3f}".replace(".", ","),
            va="center", ha="left" if val_ >= 0 else "right", fontsize=8)
ax.set_yticks(y); ax.set_yticklabels(nombres, fontsize=8)
ax.axvline(0, color="#333", lw=0.8); ax.set_xlim(-0.4, 0.45)
ax.grid(axis="x", color="#e3e3e0"); ax.grid(axis="y", visible=False)
ax.set_xlabel("Correlación de Spearman (validación 2023)")
ax.set_title("c. Señal: Spearman de cada fuente")

fig.tight_layout()
DIAG.mkdir(parents=True, exist_ok=True)
fig.savefig(DIAG / "08_diagnostico_fuentes.png", dpi=170); plt.close(fig)

resumen = {
    "sha256_trayectorias": huella_tray,
    "pozos_con_trayectoria": int(m.tiene.sum()),
    "cobertura_pct": cob.to_dict(),
    "cobertura_prueba_por_operadora": cob_op,
    "q12_por_m_por_unidad_2016_2023": {str(int(k)): {"mediana": round(float(r["median"]), 2), "n": int(r["count"])}
                                      for k, r in por_unidad.iterrows()},
    "spearman": {k: round(float(x), 3) for k, x in rho.items()},
    "vecino": {"validacion_n": int(len(vv)), "prueba_n": int((v.particion == "prueba").sum()),
               "dist_mediana_validacion_m": round(float(vv.dist_m.median()), 1),
               "dist_mediana_prueba_m": round(float(v[v.particion == "prueba"].dist_m.median()), 1),
               "incompletos_validacion": int((~vv.completo_antes.astype(bool)).sum())},
    "pad_previos": {"ceros": int((pp.previos_pad == 0).sum()), "n": int(len(pp))},
    "piso_pad_validacion": piso,
}
(DIAG / "08_diagnostico_resumen.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(resumen, ensure_ascii=False, indent=2))
