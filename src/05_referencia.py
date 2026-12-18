"""
Etapa 5 — Referencia por área (curva tipo simple)
TFI Vaca Muerta — Lucila Moreno

Calcula la mediana de Q12 por área usando solo entrenamiento (2016-2022),
predice los pozos de validación (2023) y calcula las métricas del diseño.
No toca las filas de prueba (2024-2025) en ningún momento.

Regla de respaldo (diseño congelado §6.1): si un área tiene menos de 5 pozos
de entrenamiento, se usa la mediana de TODO el entrenamiento.

Fuente: datos/procesados/tabla_pozos.csv (verificado por SHA-256 antes de leer).
"""

import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

VM = Path(__file__).resolve().parents[1] if "__file__" in globals() else Path.cwd()
SRC = VM / "datos/procesados/tabla_pozos.csv"
SHA_FILE = VM / "datos/procesados/tabla_pozos.sha256"

OUT_DIR = VM / "resultados" / "validacion"
OUT_DIR.mkdir(parents=True, exist_ok=True)

UMBRAL_RESPALDO = 5  # pozos de entrenamiento mínimos para usar la mediana del área

# --- 0. Verificar huella SHA-256 antes de leer -----------------------------
esperado = SHA_FILE.read_text().split()[0]
obtenido = hashlib.sha256(SRC.read_bytes()).hexdigest()
assert esperado == obtenido, f"SHA-256 no coincide: esperado {esperado}, obtenido {obtenido}"
print(f"[OK] SHA-256 verificado: {obtenido}")

# --- 1. Cargar tabla --------------------------------------------------------
df = pd.read_csv(SRC)
assert set(df["particion"].unique()) <= {"entrenamiento", "validacion", "prueba"}

train = df[df["particion"] == "entrenamiento"].copy()
val = df[df["particion"] == "validacion"].copy()
# No se toca "prueba" en absoluto: ni se carga en una variable separada ni se usa.

print(f"[OK] Entrenamiento: {len(train)} pozos · Validación: {len(val)} pozos")

# --- 2. Mediana de Q12 por área, solo con entrenamiento ---------------------
conteo_area_train = train.groupby("area")["q12_m3"].size()
mediana_area_train = train.groupby("area")["q12_m3"].median()
mediana_general_train = train["q12_m3"].median()

areas_respaldo = conteo_area_train[conteo_area_train < UMBRAL_RESPALDO].index.tolist()

print(f"[OK] Áreas en entrenamiento: {train['area'].nunique()}")
print(f"[OK] Mediana general de entrenamiento (respaldo): {mediana_general_train:.2f} m3")
print(f"[OK] Áreas con menos de {UMBRAL_RESPALDO} pozos de entrenamiento (van a respaldo): {areas_respaldo}")

# --- 3. Función de predicción (regla de respaldo del diseño §6.1) ----------
def predecir_referencia(area):
    """Mediana de Q12 por área (entrenamiento). Si el área no está en
    entrenamiento, o tiene menos de UMBRAL_RESPALDO pozos, usa la mediana
    general de entrenamiento."""
    n = conteo_area_train.get(area, 0)
    if n < UMBRAL_RESPALDO:
        return mediana_general_train, True  # (prediccion, usa_respaldo)
    return mediana_area_train[area], False

val["prediccion_q12_m3"] = val["area"].apply(lambda a: predecir_referencia(a)[0])
val["usa_respaldo"] = val["area"].apply(lambda a: predecir_referencia(a)[1])
val["observado_q12_m3"] = val["q12_m3"]
val["error_m3"] = val["prediccion_q12_m3"] - val["observado_q12_m3"]
val["error_abs_m3"] = val["error_m3"].abs()
val["error_relativo"] = val["error_abs_m3"] / val["observado_q12_m3"]

n_val_respaldo = val["usa_respaldo"].sum()
print(f"[OK] Pozos de validación resueltos por respaldo (área chica o nueva): {n_val_respaldo} de {len(val)}")

areas_val_no_en_train = sorted(set(val["area"]) - set(train["area"]))
print(f"[OK] Áreas de validación que no existen en entrenamiento: {areas_val_no_en_train}")

# --- 4. Métricas del diseño (§6 del diseño congelado) ----------------------
mae = val["error_abs_m3"].mean()
mediana_error_abs = val["error_abs_m3"].median()
mediana_error_relativo = val["error_relativo"].median()
sesgo_medio = val["error_m3"].mean()  # prediccion - observado

ss_res = ((val["observado_q12_m3"] - val["prediccion_q12_m3"]) ** 2).sum()
ss_tot = ((val["observado_q12_m3"] - val["observado_q12_m3"].mean()) ** 2).sum()
r2 = 1 - ss_res / ss_tot

metricas = {
    "modelo": "referencia_por_area",
    "particion_evaluada": "validacion_2023",
    "n_pozos": int(len(val)),
    "n_pozos_respaldo": int(n_val_respaldo),
    "mae_m3": round(float(mae), 2),
    "mediana_error_absoluto_m3": round(float(mediana_error_abs), 2),
    "mediana_error_relativo": round(float(mediana_error_relativo), 4),
    "sesgo_medio_m3": round(float(sesgo_medio), 2),
    "r2": round(float(r2), 4),
}

print("\n--- Métricas en validación 2023 ---")
for k, v in metricas.items():
    print(f"  {k}: {v}")

# --- 5. Guardar tabla de predicciones (formato mínimo del plan) ------------
salida = val[[
    "idpozo", "sigla", "anio_primera_produccion", "particion", "rama_m",
    "operadora", "area", "prediccion_q12_m3", "observado_q12_m3",
]].copy()
salida.insert(0, "modelo", "referencia_por_area")
salida = salida.sort_values("idpozo").reset_index(drop=True)
salida.to_csv(OUT_DIR / "referencia.csv", index=False)

tabla_metricas = pd.DataFrame([metricas])
tabla_metricas.to_csv(OUT_DIR / "referencia_metricas.csv", index=False)

with open(OUT_DIR / "referencia_resumen.json", "w", encoding="utf-8") as f:
    json.dump(
        {
            "metricas": metricas,
            "umbral_respaldo_pozos_entrenamiento": UMBRAL_RESPALDO,
            "areas_entrenamiento_bajo_umbral": areas_respaldo,
            "areas_validacion_ausentes_en_entrenamiento": areas_val_no_en_train,
            "mediana_general_entrenamiento_m3": round(float(mediana_general_train), 2),
        },
        f, ensure_ascii=False, indent=2,
    )

print(f"\n[OK] Guardado en {OUT_DIR}")

# --- 6. Verificación manual de un pozo --------------------------------------
pozo_verif = val.sort_values("idpozo").iloc[0]
print("\n--- Verificación manual ---")
print(f"Pozo idpozo={pozo_verif['idpozo']} ({pozo_verif['sigla']}), área = {pozo_verif['area']}")
n_train_area = conteo_area_train.get(pozo_verif['area'], 0)
print(f"Pozos de entrenamiento en esa área: {n_train_area}")
if n_train_area < UMBRAL_RESPALDO:
    print(f"  -> menos de {UMBRAL_RESPALDO}: se usa la mediana GENERAL de entrenamiento = {mediana_general_train:.2f} m3")
else:
    valores = train.loc[train["area"] == pozo_verif['area'], "q12_m3"].sort_values().tolist()
    print(f"  -> Q12 (m3) de esos pozos, ordenados: {valores}")
    print(f"  -> mediana = {mediana_area_train[pozo_verif['area']]:.2f} m3")
print(f"Predicción registrada en la tabla: {pozo_verif['prediccion_q12_m3']:.2f} m3")
print(f"Observado: {pozo_verif['observado_q12_m3']:.2f} m3")
print(f"Error: {pozo_verif['prediccion_q12_m3'] - pozo_verif['observado_q12_m3']:.2f} m3 "
      f"({pozo_verif['error_relativo']*100:.1f} % relativo)")

# --- 7. Gráfico: predicho vs. observado (validación 2023) -------------------
fig, ax = plt.subplots(figsize=(6.5, 6.5), dpi=150)

sin_respaldo = val[~val["usa_respaldo"]]
con_respaldo = val[val["usa_respaldo"]]

ax.scatter(sin_respaldo["observado_q12_m3"], sin_respaldo["prediccion_q12_m3"],
           s=28, alpha=0.6, color="#1a5fb4", label=f"Área con ≥ {UMBRAL_RESPALDO} pozos de entrenamiento (n={len(sin_respaldo)})")
ax.scatter(con_respaldo["observado_q12_m3"], con_respaldo["prediccion_q12_m3"],
           s=28, alpha=0.75, color="#e67e22", marker="^",
           label=f"Resuelto por respaldo (n={len(con_respaldo)})")

lim_max = max(val["observado_q12_m3"].max(), val["prediccion_q12_m3"].max()) * 1.05
ax.plot([0, lim_max], [0, lim_max], color="#555", linestyle="--", linewidth=1, label="Predicción = observado")

ax.set_xlabel("Q12 observado (m³)")
ax.set_ylabel("Q12 predicho — referencia por área (m³)")
ax.set_title("Referencia por área: predicho vs. observado\nValidación 2023 (232 pozos)")
ax.set_xlim(0, lim_max)
ax.set_ylim(0, lim_max)
ax.set_aspect("equal", adjustable="box")
ax.legend(loc="upper left", fontsize=8, framealpha=0.9)
ax.grid(alpha=0.25)

fig.tight_layout()
fig.savefig(OUT_DIR / "05_predicho_vs_observado.png")
plt.close(fig)
print(f"[OK] Gráfico guardado: {OUT_DIR / '05_predicho_vs_observado.png'}")
