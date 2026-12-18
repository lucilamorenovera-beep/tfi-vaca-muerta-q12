"""Etapa 10 · Tablas complementarias del análisis de errores.

Guarda como CSV dos tablas de `10_analisis_errores.md` que se habían calculado sin archivo propio
(observación de la revisión cruzada con OpenCode/Hy4 del 20/11/2026):

- §3: compresión hacia el medio (sesgo por quinto de Q12 observado) → `10_compresion_quintiles.csv`
- §1 y §13: subgrupo de pozos típicos (YPF, rama 2000–4000 m, área con 5 pozos previos o más,
  sin meses en cero) → `10_subgrupo_tipico.csv`

No entrena ni elige nada: reutiliza la lectura de `10_analisis_errores.py`, que verifica la huella de
la tabla y la de `predicciones.csv` contra el sello de la etapa 9.

Uso (desde vm/):  python src/10_tablas_complementarias.py
"""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

_spec = importlib.util.spec_from_file_location("analisis10", Path(__file__).with_name("10_analisis_errores.py"))
a = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(a)
c = a.c

MODELOS_QUINTIL = [a.REF, a.TPF, "random_forest (b)"]


def compresion_quintiles(d, M):
    y = d["q12_m3"].values
    q = pd.qcut(y, 5, labels=False)
    filas = []
    for k in range(5):
        mask = q == k
        fila = {"quinto": k + 1, "n_pozos": int(mask.sum()),
                "q12_observado_mediana_m3": float(np.median(y[mask]))}
        for m in MODELOS_QUINTIL:
            fila[f"sesgo_{m}"] = float((M[m][mask] - y[mask, None]).mean())
        filas.append(fila)
    return pd.DataFrame(filas)


def subgrupo_tipico(d, M, ajuste):
    y = d["q12_m3"].values
    n_area = ajuste.groupby("area").size()
    ok = set(n_area[n_area >= c.MIN_POZOS_RESPALDO].index)
    mask = ((d["operadora"] == c.OPERADORA_YPF) & d["rama_m"].between(2000, 4000)
            & d["area"].isin(ok) & (d["meses_cero"] == 0)).values
    filas = []
    for m in c.ORDEN:
        P = M[m][mask]
        yh = P.mean(1)
        filas.append({"modelo": m, "n_pozos": int(mask.sum()),
                      "mae_m3": float(np.abs(P - y[mask, None]).mean(0).mean()),
                      "sesgo_medio_m3": float((P - y[mask, None]).mean()),
                      "dentro_25pct": float((np.abs(yh - y[mask]) / y[mask] <= 0.25).mean())})
    return pd.DataFrame(filas)


def main():
    t, p, _ = a.leer()
    d = t[t["particion"] == "prueba"].sort_values("idpozo").reset_index(drop=True)
    ajuste = t[t["particion"] != "prueba"]
    M = a.matrices(p, d["idpozo"].values)
    cq = compresion_quintiles(d, M)
    cq.to_csv(a.OUT / "10_compresion_quintiles.csv", index=False)
    st = subgrupo_tipico(d, M, ajuste)
    st.to_csv(a.OUT / "10_subgrupo_tipico.csv", index=False)
    with pd.option_context("display.width", 200, "display.max_columns", 20):
        print(cq.round(0)); print(st.round(3))
    print(f"[OK] Guardados 10_compresion_quintiles.csv y 10_subgrupo_tipico.csv en {a.OUT}")


if __name__ == "__main__":
    main()
