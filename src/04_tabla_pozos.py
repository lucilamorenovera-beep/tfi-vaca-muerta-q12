# %% [markdown]
# # Etapa 4 · Construcción de la tabla pozo × variables
# TFI Vaca Muerta · Generado con IA (Claude, Anthropic) · revisión: Lucila Moreno.
#
# Ejecutar desde la carpeta `vm/`:  `python src/04_tabla_pozos.py`
#
# Qué hace:
#   1. verifica las huellas SHA-256 de los originales;
#   2. reconstruye la población auditada (etapa 2) y comprueba que coincide pozo por pozo
#      con `resultados/auditoria/02_pozos_auditoria.csv`;
#   3. calcula Q12 según el §3.1 del diseño congelado (meses calendario, ceros cuentan,
#      imputación R-D6 de un mes sin declarar);
#   4. une producción y fractura por `idpozo` (reglas R-F1 a R-F5) y aplica la plausibilidad
#      R-P3 a R-P7 (fuera de rango -> faltante);
#   5. calcula las intensidades por metro de rama;
#   6. aproxima el PAD (enlace simple a < 50 m) y lo cuenta por partición;
#   7. guarda la tabla, la verificación de dos pozos y la reconciliación con los 1550 pozos
#      preliminares de la propuesta.
#
# Protección de la prueba (diseño §10): la tabla trae Q12 de los 1606 pozos, pero este script
# NO imprime ni resume Q12 de 2024–2025. Los únicos chequeos sobre la prueba son conteos de filas.

# %%
import hashlib, json, sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.sparse.csgraph import connected_components
from sklearn.neighbors import BallTree

VM = Path(__file__).resolve().parents[1] if "__file__" in globals() else Path.cwd()
ORIG = VM / "datos" / "originales"
AUD = VM / "resultados" / "auditoria"
PROC = VM / "datos" / "procesados"
OUT = VM / "resultados" / "tabla"
PROC.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)

esperadas = dict(l.split()[::-1] for l in (ORIG / "SHA256SUMS.txt").read_text().split("\n") if l.strip())
for nombre, h in esperadas.items():
    real = hashlib.sha256((ORIG / nombre).read_bytes()).hexdigest()
    if real != h:
        sys.exit(f"ERROR: {nombre} no coincide con SHA256SUMS.txt. Restaurar el original antes de seguir.")
print("Huellas SHA-256: OK")

# %% Parámetros (copiados de la auditoría y del diseño congelado; no se cambian acá)
PARTICION = {**{a: "entrenamiento" for a in range(2016, 2023)}, 2023: "validacion", 2024: "prueba", 2025: "prueba"}
TOL_FRACTURA_MESES = 1                       # R-F4
CORTE_FECHAS = pd.Timestamp("2026-10-30")   # R-F3
PLAUS = {"espaciado_m": (20, 300), "arena_t_m": (0.3, 10), "agua_m3_m": (3, 100),
         "presion_psi": (5000, 20000), "potencia_hp": (5000, 100000)}          # R-P3 a R-P7
CAJA_CUENCA = {"x": (-71.5, -66), "y": (-41, -34)}                             # R-D11
ARRANQUE_IRREGULAR_CEROS = 6
PAD_UMBRAL_M = 50                            # diseño §8.2
RADIO_TIERRA_M = 6_371_000
OPERADORA_CANONICA = {
    "VISTA OIL & GAS ARGENTINA SAU": "VISTA", "Vista Oil & Gas Argentina SA": "VISTA",
    "VISTA ENERGY ARGENTINA SAU": "VISTA",
    "PAN AMERICAN ENERGY SL": "PAN AMERICAN ENERGY",
    "PAN AMERICAN ENERGY (SUCURSAL ARGENTINA) LLC": "PAN AMERICAN ENERGY",
    "WINTERSHALL ENERGIA S.A.": "WINTERSHALL", "WINTERSHALL DEA ARGENTINA S.A": "WINTERSHALL",
    "GEOPARK ARGENTINA S.A.": "GEOPARK", "GEOPARK ARGENTINA LTD. (SUCURSAL ARGENTINA)": "GEOPARK",
    "PLUSPETROL S.A.": "PLUSPETROL", "PLUSPETROL CUENCA NEUQUINA S.R.L.": "PLUSPETROL",
}

def ym_txt(v):
    v = int(v); return f"{v // 12}-{v % 12 + 1:02d}"

R = {}  # resumen para el documento

# %% Lectura
p = pd.read_csv(ORIG / "noconv.csv", encoding="utf-8-sig", low_memory=False)
f = pd.read_csv(ORIG / "fractura.csv", encoding="utf-8-sig",
                parse_dates=["fecha_inicio_fractura", "fecha_fin_fractura", "fecha_data"])
p["ym"] = p["anio"] * 12 + p["mes"] - 1
ULTIMO_YM = int(p["ym"].max())
assert p.duplicated(["idpozo", "anio", "mes"]).sum() == 0, "hay filas pozo-mes duplicadas"
aud = pd.read_csv(AUD / "02_pozos_auditoria.csv", index_col="idpozo")
pob = aud[aud.incluido].copy()
print(f"Población de la auditoría: {len(pob)} pozos")

# %% [markdown]
# ## 1. Producción: primer mes, atributos y ventana de 12 meses

# %%
vm = p[p.formacion == "vaca muerta"].sort_values(["idpozo", "ym"]).copy()
ym0 = vm[vm.prod_pet > 0].groupby("idpozo").ym.min().rename("ym0")          # R-D1
vm = vm[vm.idpozo.isin(pob.index)].join(ym0, on="idpozo")
fila0 = vm[vm.ym == vm.ym0].set_index("idpozo").reindex(pob.index)

T = pd.DataFrame(index=pob.index)
T["sigla"] = fila0.sigla
T["operadora"] = fila0.empresa.map(lambda e: OPERADORA_CANONICA.get(e, e))   # R-D3
T["area"] = fila0.areapermisoconcesion.str.strip()
T["ym0"] = fila0.ym0.astype(int)
T["primer_mes"] = T.ym0.map(ym_txt)
T["anio_primera_produccion"] = T.ym0 // 12
T["particion"] = T.anio_primera_produccion.map(PARTICION)
T["x_lon"] = fila0.coordenadax.where(fila0.coordenadax.between(*CAJA_CUENCA["x"]))  # R-D11
T["y_lat"] = fila0.coordenaday.where(fila0.coordenaday.between(*CAJA_CUENCA["y"]))

# Coherencia con la auditoría (mismo pozo, mismo año, misma operadora y área)
assert (T.anio_primera_produccion == pob.anio_primera_produccion).all()
assert (T.operadora == pob.operadora).all()
assert (T.area == pob.area.str.strip()).all()
assert (T.particion == pob.particion).all()
R["coord_fuera_caja"] = int(T[["x_lon", "y_lat"]].isna().any(axis=1).sum())

# %% Q12 (diseño §3.1)
def calcular_q12(g, y0):
    """g: filas de Vaca Muerta del pozo (ym, prod_pet). Devuelve Q12 y el detalle de imputación."""
    serie = g.set_index("ym").prod_pet.clip(lower=0)                    # R-D8: negativos -> 0
    ventana = range(y0, y0 + 12)
    faltan = [m for m in ventana if m not in serie.index]
    if len(faltan) >= 2:                                                 # R-D6
        return np.nan, "excluir", ""
    valores = {m: serie[m] for m in ventana if m in serie.index}
    detalle = ""
    if faltan:
        m = faltan[0]
        vecinos = [serie[v] for v in (m - 1, m + 1) if v in serie.index]  # m+1 puede ser el mes 13
        valores[m] = float(np.mean(vecinos))
        detalle = f"{ym_txt(m)} = promedio de {len(vecinos)} mes(es) vecino(s)"
    return float(sum(valores.values())), ("imputado" if faltan else "completo"), detalle

res = {i: calcular_q12(g, int(T.at[i, "ym0"])) for i, g in vm.groupby("idpozo")}
T["q12_m3"] = [res[i][0] for i in T.index]
T["ventana"] = [res[i][1] for i in T.index]
T["mes_imputado"] = [res[i][2] for i in T.index]
assert (T.ventana != "excluir").all(), "hay pozos con 2 o más meses faltantes (R-D6)"
assert T.q12_m3.notna().all()
win = vm[(vm.ym >= vm.ym0) & (vm.ym <= vm.ym0 + 11)]
T["meses_cero"] = win.assign(z=win.prod_pet <= 0).groupby("idpozo").z.sum().reindex(T.index).astype(int)
T["mes_faltante_imputado"] = T.ventana == "imputado"
T["arranque_irregular"] = T.meses_cero >= ARRANQUE_IRREGULAR_CEROS
assert (T.mes_faltante_imputado == pob.mes_faltante_imputable.astype(bool)).all()
assert (T.arranque_irregular == pob.arranque_irregular.astype(bool)).all()
R["imputados_por_particion"] = T[T.mes_faltante_imputado].particion.value_counts().to_dict()
R["meses_imputados"] = T[T.mes_faltante_imputado].mes_imputado.str[:7].value_counts().to_dict()
R["q12_no_nulo_por_particion"] = T.groupby("particion").q12_m3.count().to_dict()   # solo conteos

# %% [markdown]
# ## 2. Fractura: reglas R-F1 a R-F5 y unión por `idpozo`

# %%
fv = f[f.formacion_productiva == "vaca muerta"].copy()
fv["arena_t"] = fv.arena_bombeada_nacional_tn + fv.arena_bombeada_importada_tn
DISENO = ["longitud_rama_horizontal_m", "cantidad_fracturas", "tipo_terminacion", "arena_bombeada_nacional_tn",
          "arena_bombeada_importada_tn", "agua_inyectada_m3", "presion_maxima_psi",
          "potencia_equipos_fractura_hp", "fecha_inicio_fractura", "fecha_fin_fractura"]
fv = fv.drop_duplicates(["idpozo"] + DISENO, keep="last")                                    # R-F1
fv = fv.sort_values("fecha_data").drop_duplicates(["idpozo", "fecha_inicio_fractura"], keep="last")  # R-F2
ini = fv[["fecha_inicio_fractura", "fecha_fin_fractura"]].where(lambda d: d <= CORTE_FECHAS).min(axis=1)  # R-F3
fv["ym_frac"] = ini.dt.year * 12 + ini.dt.month - 1
fv["ym0"] = fv.idpozo.map(ym0)
fv["posterior"] = fv.ym_frac > fv.ym0 + TOL_FRACTURA_MESES                                   # R-F4
prev = fv[~fv.posterior & fv.idpozo.isin(T.index)]
agg = prev.groupby("idpozo").agg(                                                            # R-F5
    n_registros_fractura=("idpozo", "size"),
    rama_m=("longitud_rama_horizontal_m", "max"), etapas=("cantidad_fracturas", "sum"),
    arena_t=("arena_t", "sum"), agua_m3=("agua_inyectada_m3", "sum"),
    presion_psi=("presion_maxima_psi", "max"), potencia_hp=("potencia_equipos_fractura_hp", "max"),
    tipo_terminacion=("tipo_terminacion", "first"), ym_frac=("ym_frac", "min"))
T = T.join(agg, how="left")      # unión 1 a 1: un pozo, una terminación agregada
assert T.n_registros_fractura.notna().all(), "pozo de la población sin fractura previa"
assert len(T) == len(pob) and T.index.is_unique
assert (T.n_registros_fractura == pob.n_registros).all()
T["refractura_descartada"] = T.index.isin(fv[fv.posterior].idpozo)
T["meses_fractura_a_produccion"] = T.ym0 - T.ym_frac
T["frac_mas_24m_antes"] = T.meses_fractura_a_produccion > 24
assert (T.frac_mas_24m_antes == pob.frac_mas_24m_antes.astype(bool)).all()
R["registros_agregados"] = int((T.n_registros_fractura > 1).sum())
R["refractura_descartada"] = int(T.refractura_descartada.sum())

# %% Plausibilidad (R-P3 a R-P7): fuera de rango -> faltante. Intensidades con los valores originales.
crudo = pd.DataFrame({"espaciado_m": T.rama_m / T.etapas, "arena_t_m": T.arena_t / T.rama_m,
                      "agua_m3_m": T.agua_m3 / T.rama_m, "presion_psi": T.presion_psi,
                      "potencia_hp": T.potencia_hp})
for var, base in [("espaciado_m", "etapas"), ("arena_t_m", "arena_t"), ("agua_m3_m", "agua_m3"),
                  ("presion_psi", "presion_psi"), ("potencia_hp", "potencia_hp")]:
    lo, hi = PLAUS[var]
    fuera = crudo[var].isna() | (crudo[var] < lo) | (crudo[var] > hi) | (T[base] <= 0)
    T[f"{base}_marcado"] = fuera
    assert (fuera == pob[f"{base}_marcado"].astype(bool)).all(), f"marca distinta de la auditoría: {base}"
    T.loc[fuera, base] = np.nan
R["faltantes_por_variable"] = T[["etapas", "arena_t", "agua_m3", "presion_psi", "potencia_hp",
                                 "tipo_terminacion"]].isna().sum().to_dict()

T["etapas_por_1000m"] = T.etapas / T.rama_m * 1000
T["arena_t_m"] = T.arena_t / T.rama_m
T["agua_m3_m"] = T.agua_m3 / T.rama_m
T["q12_por_m"] = T.q12_m3 / T.rama_m        # objetivo de la forma (b)
assert (T.rama_m >= 500).all()

# %% [markdown]
# ## 3. PAD aproximado: enlace simple a menos de 50 m (diseño §8.2)

# %%
coords = np.radians(T[["y_lat", "x_lon"]].to_numpy())
arbol = BallTree(coords, metric="haversine")
vecinos = arbol.query_radius(coords, r=PAD_UMBRAL_M / RADIO_TIERRA_M)
filas = np.repeat(np.arange(len(T)), [len(v) for v in vecinos])
cols = np.concatenate(vecinos)
from scipy.sparse import coo_matrix
grafo = coo_matrix((np.ones(len(filas)), (filas, cols)), shape=(len(T), len(T)))
n_pad, etiqueta = connected_components(grafo, directed=False)
# Numeración estable: por el menor idpozo de cada grupo
orden = pd.Series(T.index, index=etiqueta).groupby(level=0).min().sort_values()
nuevo = {e: k + 1 for k, e in enumerate(orden.index)}
T["pad"] = [f"PAD{nuevo[e]:04d}" for e in etiqueta]
T["pozos_en_pad"] = T.groupby("pad").pad.transform("size")
pad_part = T.groupby("particion").pad.nunique().reindex(["entrenamiento", "validacion", "prueba"])
R["pad_total"] = int(n_pad)
R["pad_por_particion"] = pad_part.to_dict()
R["pad_tamanio_dist"] = T.groupby("pad").size().value_counts().sort_index().to_dict()
cruce = T.groupby("pad").particion.nunique()
R["pad_en_mas_de_una_particion"] = int((cruce > 1).sum())
R["pozos_en_pad_mixto"] = int(T.pad.isin(cruce[cruce > 1].index).sum())
# PAD de validación o prueba que tienen algún pozo en entrenamiento
tiene_entr = set(T[T.particion == "entrenamiento"].pad)
R["pozos_val_con_vecino_en_entrenamiento"] = int(T[(T.particion == "validacion") & T.pad.isin(tiene_entr)].shape[0])
R["pozos_prueba_con_vecino_en_entrenamiento_o_val"] = int(
    T[(T.particion == "prueba") & T.pad.isin(set(T[T.particion != "prueba"].pad))].shape[0])
print(f"PAD: {n_pad} grupos; por partición {pad_part.to_dict()}")

# %% [markdown]
# ## 4. Conteos por año y partición

# %%
conteo = (T.groupby(["anio_primera_produccion", "particion"])
          .agg(pozos=("sigla", "size"), pad=("pad", "nunique"), operadoras=("operadora", "nunique"),
               areas=("area", "nunique"), imputados=("mes_faltante_imputado", "sum"),
               arranque_irregular=("arranque_irregular", "sum"))
          .reset_index())
part = T.groupby("particion").size().reindex(["entrenamiento", "validacion", "prueba"])
R["pozos_por_particion"] = part.to_dict()
R["pozos_por_anio"] = T.anio_primera_produccion.value_counts().sort_index().to_dict()
assert part.to_dict() == {"entrenamiento": 755, "validacion": 232, "prueba": 619}
print(conteo.to_string(index=False))

# %% [markdown]
# ## 5. Verificación manual de dos pozos (tarea 4)
# Se eligen con una regla fija, solo de entrenamiento y validación:
# (a) el pozo de entrenamiento de menor idpozo que tiene una refractura descartada (R-F4): prueba que la
#     unión toma el registro anterior a la producción y no el posterior. (En la población ningún pozo
#     junta dos registros previos, así que R-F5 no se puede ilustrar.)
# (b) el pozo de validación de menor idpozo con el mes 2024-09 imputado (Shell, R-D6).

# %%
pozo_a = T[(T.particion == "entrenamiento") & T.refractura_descartada].index.min()
pozo_b = T[(T.particion == "validacion") & T.mes_faltante_imputado].index.min()
verif = []
for pozo in (pozo_a, pozo_b):
    y0 = int(T.at[pozo, "ym0"])
    g = vm[(vm.idpozo == pozo) & (vm.ym.between(y0 - 1, y0 + 12))][["ym", "prod_pet", "empresa"]].copy()
    g["mes_ventana"] = g.ym - y0 + 1
    g["mes"] = g.ym.map(ym_txt)
    g["pozo"] = pozo
    verif.append(g[["pozo", "mes", "mes_ventana", "prod_pet", "empresa"]])
    fr = f[f.idpozo == pozo][["idpozo", "sigla", "formacion_productiva", "fecha_inicio_fractura",
                              "fecha_fin_fractura", "longitud_rama_horizontal_m", "cantidad_fracturas",
                              "arena_bombeada_nacional_tn", "arena_bombeada_importada_tn",
                              "agua_inyectada_m3", "presion_maxima_psi", "tipo_terminacion", "fecha_data"]]
    fr.to_csv(OUT / f"04_verificacion_fractura_pozo_{pozo}.csv", index=False)
pd.concat(verif).to_csv(OUT / "04_verificacion_produccion.csv", index=False)
R["verificacion_pozos"] = [int(pozo_a), int(pozo_b)]

# %% [markdown]
# ## 6. Reconciliación con los 1550 pozos preliminares de la propuesta (tarea 5)
# Se reconstruye el conjunto preliminar del 05/11 con sus criterios (descritos en la propuesta):
# 12 meses con fila desde el primer mes con petróleo, tipo de pozo = el del ÚLTIMO mes, fractura =
# el último registro del pozo sin filtrar fechas, rama > 0 y primera producción desde 2016.
# Es solo para comparar conjuntos: no se usa para construir la tabla.

# %%
pp = p[p.formacion.str.lower().str.contains("vaca muerta", na=False)].copy()
t0 = pp[pp.prod_pet > 0].groupby("idpozo").ym.min().rename("t0")
pp = pp.join(t0, on="idpozo", how="inner")
pp["k"] = pp.ym - pp.t0
pre = pp[(pp.k >= 0) & (pp.k < 12)].groupby("idpozo").k.nunique().rename("n").to_frame()
pre = pre.join(t0).join(pp.sort_values("ym").groupby("idpozo").tipopozo.last())
fpre = f[(f.cuenca.str.upper() == "NEUQUINA") & (f.formacion_productiva.str.lower() == "vaca muerta")]
fpre = fpre.drop_duplicates("idpozo", keep="last").set_index("idpozo")
pre = pre.join(fpre[["longitud_rama_horizontal_m"]], how="inner")
pre["anio"] = pre.t0 // 12
prelim = pre[(pre.n == 12) & (pre.tipopozo == "Petrolífero") & (pre.anio >= 2016)
             & (pre.longitud_rama_horizontal_m > 0)]
R["preliminar_reconstruido"] = len(prelim)
R["preliminar_por_particion"] = prelim.anio.map(PARTICION).value_counts().reindex(
    ["entrenamiento", "validacion", "prueba"]).to_dict()

solo_tfi = T.index.difference(prelim.index)
solo_pre = prelim.index.difference(T.index)
rec = []
for i in solo_tfi:
    if T.at[i, "mes_faltante_imputado"]:
        m = "un mes sin declarar: la propuesta exigía 12 filas; el TFI lo imputa (R-D6)"
    elif pre.tipopozo.get(i) != "Petrolífero" and i in pre.index:
        m = "tipo de pozo: la propuesta usaba el último mes; el TFI usa el primer mes con petróleo (R-D2)"
    elif i not in fpre.index or fpre.at[i, "longitud_rama_horizontal_m"] <= 0:
        m = "fractura: el último registro tiene rama 0 o no es de la cuenca; el TFI agrega registros previos (R-F2 a R-F5)"
    else:
        m = "otro"
    rec.append({"idpozo": i, "en": "solo TFI", "particion_tfi": T.at[i, "particion"], "motivo": m})
for i in solo_pre:
    a = aud.loc[i] if i in aud.index else None
    if a is None:
        m = "no está en la auditoría (no es pozo de Vaca Muerta con petróleo según R-D1)"
    else:
        m = f"excluido por la auditoría: {a.motivo_exclusion}"
    rec.append({"idpozo": i, "en": "solo preliminar", "particion_tfi": "",
                "anio_preliminar": int(prelim.at[i, "anio"]), "motivo": m})
rec = pd.DataFrame(rec)
rec.to_csv(OUT / "04_reconciliacion_1550.csv", index=False)
R["reconciliacion"] = {"en_ambos": int(len(T.index.intersection(prelim.index))),
                       "solo_tfi": int(len(solo_tfi)), "solo_preliminar": int(len(solo_pre)),
                       "motivos": rec.groupby(["en", "motivo"]).size().reset_index(name="pozos").to_dict("records")}
# Pozos en ambos conjuntos pero en distinta partición (cambia el primer mes)
ambos = T.index.intersection(prelim.index)
R["reconciliacion"]["distinto_anio"] = int((T.loc[ambos, "anio_primera_produccion"] != prelim.loc[ambos, "anio"]).sum())
print(json.dumps(R["reconciliacion"], ensure_ascii=False, indent=1))

# %% Guardar la tabla
COLS = ["sigla", "operadora", "area", "primer_mes", "anio_primera_produccion", "particion", "pad", "pozos_en_pad",
        "x_lon", "y_lat", "tipo_terminacion", "rama_m", "etapas", "arena_t", "agua_m3", "presion_psi",
        "etapas_por_1000m", "arena_t_m", "agua_m3_m", "q12_m3", "q12_por_m",
        # trazabilidad y banderas (no son variables de entrada; diseño §4.2)
        "n_registros_fractura", "refractura_descartada", "meses_fractura_a_produccion",
        "mes_faltante_imputado", "mes_imputado", "meses_cero", "arranque_irregular", "frac_mas_24m_antes",
        "etapas_marcado", "arena_t_marcado", "agua_m3_marcado", "presion_psi_marcado"]
tabla = T[COLS].sort_values(["anio_primera_produccion", "primer_mes"]).copy()
for c in ["rama_m", "etapas", "arena_t", "agua_m3", "presion_psi", "q12_m3"]:
    tabla[c] = tabla[c].round(2)
for c in ["etapas_por_1000m", "arena_t_m", "agua_m3_m", "q12_por_m", "x_lon", "y_lat"]:
    tabla[c] = tabla[c].round(6)
tabla.to_csv(PROC / "tabla_pozos.csv", index_label="idpozo", encoding="utf-8")
h = hashlib.sha256((PROC / "tabla_pozos.csv").read_bytes()).hexdigest()
(PROC / "tabla_pozos.sha256").write_text(f"{h}  tabla_pozos.csv\n")
conteo.to_csv(OUT / "04_conteos_por_anio.csv", index=False)
R["tabla_sha256"] = h
R["tabla_filas"], R["tabla_columnas"] = tabla.shape
(OUT / "04_resumen.json").write_text(json.dumps(R, ensure_ascii=False, indent=1, default=str))
print(f"Tabla: {tabla.shape[0]} filas × {tabla.shape[1]} columnas · SHA-256 {h[:12]}…")
