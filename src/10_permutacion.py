"""
Etapa 10 — Importancia por permutación en la prueba 2024–2025
TFI Vaca Muerta — Lucila Moreno (código generado con IA, Claude; ver declaración en 10_analisis_errores.md)

Pregunta: ¿qué entradas usa cada modelo para predecir los pozos futuros? Se reentrena cada modelo
con 2016–2023 exactamente como en la etapa 9 (hiperparámetros de config/08_modelo_final.json,
adenda 01, semillas 0 a 4 en los modelos con aleatoriedad) y, sobre los 619 pozos de prueba, se
mezcla al azar una entrada (o un grupo de entradas, con la misma permutación de filas) y se mide
cuánto sube el MAE. Si sube mucho, el modelo depende de esa información; si no cambia, no la usa
(o la recupera de otra entrada correlacionada; por eso también se permutan grupos).

No elige nada ni cambia ningún resultado de la etapa 9: es una explicación del modelo (M2,
transparencia y explicabilidad). La referencia por área no se analiza: usa solo el área.

Detalles: R permutaciones por entrada (default_rng(2026)); el aumento se promedia en semillas y
permutaciones. En la forma (b), permutar la rama también cambia el factor que multiplica la
predicción por metro: su importancia incluye ese papel.

Uso (desde vm/):
  python src/10_permutacion.py                                   # rf_a, ridge_b
  python src/10_permutacion.py --modelos tabpfn_a --repeticiones 5   (Colab, GPU)
Salidas: resultados/analisis/10_permutacion_<modelo>.csv y 10_permutacion.png
"""
import argparse
import hashlib
import importlib.util
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

_spec = importlib.util.spec_from_file_location("prueba09", Path(__file__).with_name("09_prueba.py"))
p9 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(p9)
c, c7, plt = p9.c, p9.c7, p9.plt

BASE = c7.BASE
CONFIG = BASE / "config/08_modelo_final.json"
SHA_CONFIG = "c13a7173550e0225fce4d3403dcd333f31466fa2428dbb1ed2d1e5c19173aeb0"
OUT = BASE / "resultados/analisis"
SEMILLA = 2026
GRUPOS = {
    "Ubicación (coordenadas y área)": ["x_lon", "y_lat", "area"],
    "Tamaño de la terminación (rama, etapas, arena, agua)": ["rama_m", "etapas", "arena_t", "agua_m3"],
    "Intensidades por metro": ["etapas_por_1000m", "arena_t_m", "agua_m3_m"],
    "Operadora": ["operadora"],
    "Año": ["anio_primera_produccion"],
    "Presión y tipo de terminación": ["presion_psi", "tipo_terminacion"],
}
assert sorted(sum(GRUPOS.values(), [])) == sorted(c.ENTRADAS)
NOMBRES = {"x_lon": "Longitud", "y_lat": "Latitud", "area": "Área", "operadora": "Operadora",
           "tipo_terminacion": "Tipo de terminación", "rama_m": "Rama", "etapas": "Etapas",
           "arena_t": "Arena total", "agua_m3": "Agua total", "presion_psi": "Presión máxima",
           "etapas_por_1000m": "Etapas por 1000 m", "arena_t_m": "Arena por metro",
           "agua_m3_m": "Agua por metro", "anio_primera_produccion": "Año"}


def leer():
    assert hashlib.sha256(c7.SRC.read_bytes()).hexdigest() == c7.SHA_FILE.read_text().split()[0], "la tabla cambió"
    assert hashlib.sha256(CONFIG.read_bytes()).hexdigest() == SHA_CONFIG, "la configuración cambió"
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    df = pd.read_csv(c7.SRC)
    ajuste = df[df["particion"] != "prueba"].reset_index(drop=True)
    prueba = df[df["particion"] == "prueba"].reset_index(drop=True)
    assert len(ajuste) == 987 and len(prueba) == 619
    return cfg, ajuste, prueba


def importancia(nombre, cfg, ajuste, prueba, n_rep):
    base, forma = nombre.split(" ")[0], nombre[-2]
    crear, extra = p9.fabricas({base})[base]
    semillas = c.SEMILLAS if base in p9.CON_SEMILLAS else [0]
    y = prueba["q12_m3"].values
    piezas = [(f, [f]) for f in c.ENTRADAS] + [(g, cols) for g, cols in GRUPOS.items()]
    filas, maes_base = [], []
    t0 = time.time()
    for s in semillas:
        m, pred = c.ajustar_y_predecir(crear, p9.params_de(cfg, nombre), s, c.para_ajuste(ajuste),
                                       prueba, forma, **extra)
        mae0 = float(np.mean(np.abs(pred - y)))
        maes_base.append(mae0)
        rng = np.random.default_rng(SEMILLA)          # mismas permutaciones para todas las semillas
        for r in range(n_rep):
            orden = rng.permutation(len(prueba))
            for pieza, cols in piezas:
                d = prueba.copy()
                d[cols] = prueba[cols].values[orden]
                mae = float(np.mean(np.abs(c.predecir(m, d, forma) - y)))
                filas.append({"modelo": nombre, "semilla": s, "repeticion": r, "pieza": pieza,
                              "tipo": "variable" if len(cols) == 1 and pieza in c.ENTRADAS else "grupo",
                              "mae_base_m3": mae0, "mae_permutado_m3": mae, "aumento_mae_m3": mae - mae0})
        print(f"  {c.ETIQ[nombre]} semilla {s}: MAE sin permutar {mae0:,.1f} m³ ({time.time() - t0:.0f} s)")
    det = pd.DataFrame(filas)
    res = det.groupby(["modelo", "tipo", "pieza"]).agg(
        aumento_mae_m3=("aumento_mae_m3", "mean"), desvio_m3=("aumento_mae_m3", "std"),
        mae_base_m3=("mae_base_m3", "mean")).reset_index()
    res["aumento_relativo"] = res["aumento_mae_m3"] / res["mae_base_m3"]
    res["etiqueta"] = res["pieza"].map(lambda p: NOMBRES.get(p, p))
    return res.sort_values(["tipo", "aumento_mae_m3"], ascending=[False, False]), float(np.mean(maes_base))


def controlar(nombre, mae0):
    """Compara el MAE sin permutar con el de la etapa 9 (09_metricas.csv). En los deterministas
    tiene que ser igual; con semillas puede variar si cambian las versiones de las bibliotecas."""
    f = BASE / "resultados/prueba/09_metricas.csv"
    if not f.exists():
        return
    m = pd.read_csv(f)
    v = m[(m["modelo"] == nombre) & (m["periodo"] == "total")]["mae_m3"].iat[0]
    dif = mae0 / v - 1
    estado = "[OK]" if abs(dif) < 0.005 else "[AVISO]"
    print(f"{estado} {c.ETIQ[nombre]}: MAE sin permutar {mae0:,.1f} m³ · etapa 9 {v:,.1f} m³ ({dif:+.2%})")


def grafico(tablas, ruta):
    mods = [m for m in c.ORDEN if m in tablas]
    fig, axs = plt.subplots(len(mods), 2, figsize=(13, 3.9 * len(mods)), squeeze=False)
    for i, m in enumerate(mods):
        t = tablas[m]
        for j, tipo in enumerate(["variable", "grupo"]):
            ax = axs[i, j]
            v = t[t["tipo"] == tipo].sort_values("aumento_mae_m3")
            ax.barh(v["etiqueta"], v["aumento_mae_m3"] / 1000, xerr=v["desvio_m3"] / 1000, color=c.color(m),
                    hatch="///" if c.es_b(m) else None, edgecolor="white", lw=0, error_kw={"lw": 0.8})
            ax.axvline(0, color=c.GRIS, lw=1)
            ax.set_xlabel("Aumento del MAE al permutar (miles de m³)")
            ax.set_title(f"{c.ETIQ[m]} · {'cada variable' if tipo == 'variable' else 'grupos de variables'}"
                         f"\n(MAE sin permutar {v['mae_base_m3'].iat[0]:,.0f} m³)".replace(",", "."), fontsize=9.5)
            ax.tick_params(axis="y", labelsize=8); c.estilo(ax)
            ax.grid(axis="x", color="#e3e3e0"); ax.grid(axis="y", visible=False)
    fig.tight_layout(); fig.savefig(ruta, dpi=160); plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelos", default="rf_a,ridge_b")
    ap.add_argument("--repeticiones", type=int, default=10)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    cfg, ajuste, prueba = leer()
    print(f"[OK] Tabla y configuración verificadas · ajuste 2016–2023 ({len(ajuste)}) · prueba ({len(prueba)})")
    for corto in a.modelos.split(","):
        nombre = p9.CORTOS[corto]
        res, mae0 = importancia(nombre, cfg, ajuste, prueba, a.repeticiones)
        controlar(nombre, mae0)
        res.to_csv(OUT / f"10_permutacion_{corto}.csv", index=False)
    # El gráfico junta todos los modelos ya calculados (los de Colab también, si están en la carpeta)
    tablas = {}
    for corto, nombre in p9.CORTOS.items():
        f = OUT / f"10_permutacion_{corto}.csv"
        if f.exists():
            tablas[nombre] = pd.read_csv(f)
    grafico(tablas, OUT / "10_permutacion.png")
    print(f"[OK] Listo. Resultados en {OUT}")


if __name__ == "__main__":
    main()
