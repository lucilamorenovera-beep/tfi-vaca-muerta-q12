"""
Etapa 11 — Prototipo: verifica que el TabPFN del prototipo es el mismo de la prueba
TFI Vaca Muerta — Lucila Moreno (código generado con IA, Claude; ver declaración en README.md)

Ajusta el TabPFN (a) del prototipo con 2016–2023 (como en la etapa 9), predice 20 pozos de
prueba elegidos al azar (semilla 2026) con las cinco semillas y compara con las predicciones
oficiales de vm/resultados/prueba/predicciones.csv. Es solo un control de que el código es el
mismo: no se usa para elegir ni ajustar nada.

En CPU las cifras no son idénticas a las de Colab (GPU): se aceptan diferencias relativas
menores que el 2 % por pozo y semilla.

Uso (desde vm/prototipo/):  python verificar_tabpfn.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

from modelo import Prototipo, leer_datos

AQUI = Path(__file__).resolve().parent
PRED = AQUI.parent / "resultados" / "prueba" / "predicciones.csv"
TOLERANCIA = 0.02

if __name__ == "__main__":
    d = leer_datos()
    p = Prototipo(datos=d[d["particion"] != "prueba"], anios=(2016, 2023))
    print(f"[OK] TabPFN ajustado con {len(p.ajuste)} pozos 2016–2023 en {p.segundos_ajuste} s")

    oficial = pd.read_csv(PRED, encoding="utf-8-sig")
    oficial = oficial[oficial["modelo"] == "tabpfn (a)"]
    prueba = d[d["particion"] == "prueba"].sample(20, random_state=2026)

    from modelo import ENTRADAS, NUMERICAS
    X = prueba[ENTRADAS].copy()
    X[NUMERICAS] = X[NUMERICAS].astype(float)
    filas = []
    for s, m in zip([0, 1, 2, 3, 4], p.modelos):
        pred = np.exp(m.predict(X))
        of = oficial[oficial["semilla"] == s].set_index("idpozo").loc[prueba["idpozo"], "prediccion_q12_m3"].values
        for i, pozo in enumerate(prueba["idpozo"]):
            filas.append({"idpozo": pozo, "semilla": s, "prototipo": pred[i], "oficial": of[i],
                          "dif_relativa": pred[i] / of[i] - 1})
    r = pd.DataFrame(filas)
    r.to_csv(AQUI / "verificacion_tabpfn.csv", index=False)
    peor = r["dif_relativa"].abs().max()
    print(r.groupby("semilla")["dif_relativa"].agg(lambda s: s.abs().max()).rename("dif. máxima").to_string())
    print(f"\nDiferencia relativa máxima: {peor:.4%}")
    print("[OK] el prototipo reproduce TabPFN (a) de la prueba" if peor < TOLERANCIA
          else "[ERROR] diferencias mayores que la tolerancia: revisar versiones")
