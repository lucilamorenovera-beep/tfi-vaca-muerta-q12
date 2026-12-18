"""
Etapa 7 — Comparación de los cuatro modelos en validación 2023
TFI Vaca Muerta — Lucila Moreno (código generado con IA, Claude; ver declaración en 07_arboles.md)

No entrena nada: lee las predicciones guardadas por 07_random_forest.py y 07_lightgbm.py
(random_forest.csv y lightgbm.csv, cinco semillas cada uno) y las de la referencia y Ridge, y
arma la tabla de validación de los cuatro modelos (entregable de la etapa 7), el bootstrap por
PAD de todos los pares (incluido Random Forest frente a LightGBM), los subconjuntos y los
gráficos comparativos. Si falta uno de los dos archivos, compara con el que esté.

Uso:  python src/07_comparacion.py       (después de correr los dos modelos)
"""
import importlib.util
import json
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

_spec = importlib.util.spec_from_file_location("comun", Path(__file__).with_name("07_comun.py"))
c = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(c)
plt = c.plt

train, val, sha = c.leer_datos()
y = val["q12_m3"].values
PRED = {c.REF: val[["pred_referencia"]].values, c.RIDGE: val[["pred_ridge"]].values}
resumenes = {}
for prefijo, nombre in [("random_forest", "random_forest (a)"), ("lightgbm", "lightgbm (a)")]:
    ruta = c.OUT / f"{prefijo}.csv"
    if not ruta.exists():
        print(f"[AVISO] Falta {ruta.name}: se compara sin {nombre}")
        continue
    d = pd.read_csv(ruta)
    ancho = d.pivot(index="idpozo", columns="semilla", values="prediccion_q12_m3")
    assert list(ancho.columns) == c.SEMILLAS, f"{ruta.name}: no están las semillas 0 a 4"
    ancho = ancho.loc[val["idpozo"]]                       # mismo orden que val
    assert np.allclose(d.groupby("idpozo")["observado_q12_m3"].first().loc[val["idpozo"]], y)
    PRED[nombre] = ancho.values
    resumenes[nombre] = json.loads((c.OUT / f"{prefijo}_resumen.json").read_text(encoding="utf-8"))
modelos = list(PRED)

# Tabla de los cuatro modelos
filas = []
for mod, P in PRED.items():
    ms = [c.metricas(y, P[:, k]) for k in range(P.shape[1])]
    prom = pd.DataFrame(ms).mean().to_dict(); prom["n_pozos"] = int(prom["n_pozos"])
    hp = (f"alpha={c.ALPHA_RIDGE:g}" if mod == c.RIDGE else
          ", ".join(f"{k}={v}" for k, v in resumenes[mod]["hiperparametros_elegidos"].items())
          if mod in resumenes else "")
    filas.append({"modelo": mod, "hiperparametros": hp,
                  "semillas": "0–4 (promedio)" if P.shape[1] > 1 else "—", **prom,
                  "mae_desvio_semillas_m3": float(pd.Series([m["mae_m3"] for m in ms]).std(ddof=1))
                  if P.shape[1] > 1 else 0.0})
tabla = pd.DataFrame(filas)
tabla.round(4).to_csv(c.OUT / "07_validacion_cuatro_modelos.csv", index=False)
print("\n--- Validación 2023: tabla de los modelos ---")
print(tabla.round(3).to_string(index=False))

# Bootstrap de todos los pares (a = el más complejo, b = el más simple)
bs = c.Bootstrap(val)
c.verificar_bootstrap_etapa6(bs, val)
boot = pd.DataFrame([bs.comparar(a, PRED[a], b, PRED[b])
                     for b, a in combinations(modelos, 2)])
boot.round(2).to_csv(c.OUT / "07_bootstrap_pares.csv", index=False)
print("\n--- Bootstrap por PAD, todos los pares (a − b) ---")
print(boot.round(1).to_string(index=False))

sub = c.tabla_subconjuntos(val, PRED)
sub.round(4).to_csv(c.OUT / "07_validacion_subconjuntos.csv", index=False)

# Gráfico: MAE por modelo y diferencia con la referencia
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 3.9), gridspec_kw={"width_ratios": [1, 1.15]})
for i, mod in enumerate(modelos):
    maes = np.abs(PRED[mod] - y[:, None]).mean(0) / 1000
    ax1.bar(i, maes.mean(), color=c.COLORES[mod], width=0.6)
    if len(maes) > 1:
        ax1.scatter(np.full(len(maes), i) + np.linspace(-0.15, 0.15, len(maes)), maes, s=14,
                    color=c.TINTA, zorder=3)
    ax1.text(i, maes.mean() + 0.25, f"{maes.mean():.1f}", ha="center", fontsize=8.5, color=c.TINTA)
ax1.set_xticks(range(len(modelos))); ax1.set_xticklabels([c.ETIQ[m] for m in modelos], fontsize=8)
ax1.set_ylabel("MAE validación 2023 (miles de m³)")
ax1.set_title("MAE (puntos = cada semilla)", loc="left", fontsize=9.5, color=c.TINTA); c.estilo(ax1)
bref = boot[boot["modelo_b"] == c.REF].reset_index(drop=True)
for i, r in bref.iterrows():
    ax2.errorbar(r["diferencia_mae_m3"] / 1000, i,
                 xerr=[[(r["diferencia_mae_m3"] - r["ic95_inf_m3"]) / 1000],
                       [(r["ic95_sup_m3"] - r["diferencia_mae_m3"]) / 1000]],
                 fmt="o", color=c.COLORES[r["modelo_a"]], capsize=3, lw=1.4)
ax2.axvline(0, color=c.GRIS, lw=1, ls="--")
ax2.set_yticks(range(len(bref))); ax2.set_yticklabels([c.ETIQ[m] for m in bref["modelo_a"]], fontsize=8)
ax2.set_ylim(len(bref) - 0.5, -0.5)
ax2.set_xlabel("MAE(modelo) − MAE(referencia), miles de m³\n(IC 95 %, bootstrap por PAD)")
ax2.set_title("Diferencia con la referencia (a la izquierda del 0 = mejor)", loc="left",
              fontsize=9.5, color=c.TINTA); c.estilo(ax2)
fig.tight_layout(); fig.savefig(c.OUT / "07_cuatro_modelos.png", dpi=160); plt.close(fig)

# Gráfico: curva de rama con todos los modelos disponibles
curva = None
for prefijo in ["random_forest", "lightgbm"]:
    r = c.OUT / f"{prefijo}_curva_rama.csv"
    if r.exists():
        d = pd.read_csv(r)
        curva = d if curva is None else curva.merge(d.drop(columns=[c.RIDGE]), on="rama_m")
if curva is not None:
    c.grafico_curva_rama(curva, [m for m in modelos if m in curva.columns],
                         float(train["rama_m"].max()), c.OUT / "07_curva_rama.png")

with open(c.OUT / "07_comparacion_resumen.json", "w", encoding="utf-8") as f:
    json.dump({"modelos": modelos, "sha256_tabla": sha,
               "versiones_por_modelo": {m: r["versiones"] for m, r in resumenes.items()},
               "metricas_validacion": tabla.set_index("modelo").to_dict(orient="index"),
               "bootstrap": boot.to_dict(orient="records")}, f, ensure_ascii=False, indent=2, default=str)
print(f"\n[OK] Comparación lista con {len(modelos)} modelos. Resultados en {c.OUT}")
