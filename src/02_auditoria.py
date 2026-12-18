# %% [markdown]
# # Etapa 2 · Auditoría de calidad de datos y reglas de limpieza
# TFI Vaca Muerta · Generado con IA (Claude, Anthropic) · revisión: Lucila Moreno.
#
# Ejecutar desde la carpeta `vm/`:  `python src/02_auditoria.py`
#
# Reglas de protección de la prueba: este script **no calcula Q12 ni ningún resumen
# de producción**. Solo usa la producción para (a) fechar el primer mes con petróleo,
# (b) contar meses presentes, faltantes o en cero dentro de la ventana de 12 meses.
# Las variables de diseño (rama, etapas, arena...) se miran en todos los años porque
# son entradas conocidas al terminar el pozo.

# %%
import hashlib, json, sys
from pathlib import Path
import numpy as np
import pandas as pd

VM = Path(__file__).resolve().parents[1] if "__file__" in globals() else Path.cwd()
ORIG = VM / "datos" / "originales"
OUT = VM / "resultados" / "auditoria"
OUT.mkdir(parents=True, exist_ok=True)

# Verificación de huellas antes de leer (M7: no trabajar sobre originales alterados)
esperadas = dict(l.split()[::-1] for l in (ORIG / "SHA256SUMS.txt").read_text().split("\n") if l.strip())
for nombre, h in esperadas.items():
    real = hashlib.sha256((ORIG / nombre).read_bytes()).hexdigest()
    if real != h:
        sys.exit(f"ERROR: {nombre} no coincide con SHA256SUMS.txt ({real[:12]}… ≠ {h[:12]}…). "
                 "Restaurar el original antes de seguir.")
print("Huellas SHA-256: OK")

# %% Parámetros de las reglas (fijados en la etapa 2, antes de modelar)
ANIO_MIN, ANIO_MAX = 2016, 2025
PARTICION = {**{a: "entrenamiento" for a in range(2016, 2023)}, 2023: "validacion", 2024: "prueba", 2025: "prueba"}
TOL_FRACTURA_MESES = 1        # R-F4: una fractura que empieza >1 mes después del 1.er mes con petróleo es posterior
RAMA_MIN_M = 500              # R-P1
PLAUS = {                     # R-P3 a R-P7: fuera de rango -> faltante (NaN), no se excluye el pozo
    "espaciado_m":   (20, 300),        # rama / etapas
    "arena_t_m":     (0.3, 10),        # arena total / rama
    "agua_m3_m":     (3, 100),         # agua / rama
    "presion_psi":   (5000, 20000),
    "potencia_hp":   (5000, 100000),
}
ARRANQUE_IRREGULAR_CEROS = 6  # bandera: >= 6 meses en cero dentro de la ventana
OPERADORA_CANONICA = {        # R-D3: mismas empresas con nombres distintos [S: por raíz del nombre]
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

# %% Lectura (formato documentado en la etapa 1)
p = pd.read_csv(ORIG / "noconv.csv", encoding="utf-8-sig", low_memory=False)
f = pd.read_csv(ORIG / "fractura.csv", encoding="utf-8-sig",
                parse_dates=["fecha_inicio_fractura", "fecha_fin_fractura", "fecha_data"])
p["ym"] = p["anio"] * 12 + p["mes"] - 1
ULTIMO_YM = int(p["ym"].max())
print(f"Producción: {len(p):,} filas, {p.idpozo.nunique():,} pozos, último mes {ym_txt(ULTIMO_YM)}")
print(f"Fractura:   {len(f):,} filas, {f.idpozo.nunique():,} pozos")
R = {}   # resultados para el informe

# %% [markdown]
# ## 1. Producción: Vaca Muerta y atributos por pozo

# %%
R["dup_pozo_mes"] = int(p.duplicated(["idpozo", "anio", "mes"]).sum())
vm = p[p.formacion == "vaca muerta"].sort_values(["idpozo", "ym"]).copy()
R["vm_filas"], R["vm_pozos"] = len(vm), vm.idpozo.nunique()
R["vm_cuencas"] = vm.cuenca.value_counts().to_dict()
R["vm_subtipo"] = vm.groupby("idpozo").sub_tipo_recurso.first().value_counts(dropna=False).to_dict()
R["pozos_cambia_formacion"] = int((p.groupby("idpozo").formacion.nunique() > 1).sum())
for c in ["tipopozo", "empresa", "areapermisoconcesion", "coordenadax", "coordenaday"]:
    R[f"vm_cambia_{c}"] = int((vm.groupby("idpozo")[c].nunique(dropna=False) > 1).sum())

# R-D1: primer mes con producción = primer mes con petróleo > 0
ym0 = vm[vm.prod_pet > 0].groupby("idpozo").ym.min().rename("ym0")
vm = vm.join(ym0, on="idpozo", how="inner")
R["vm_pozos_con_petroleo"] = vm.idpozo.nunique()
win = vm[(vm.ym >= vm.ym0) & (vm.ym <= vm.ym0 + 11)]
fila0 = vm[vm.ym == vm.ym0].set_index("idpozo")

# R-D2: tipo de pozo = el del primer mes con petróleo; si es «Otro tipo» o vacío,
# el más frecuente (sin «Otro tipo») dentro de la ventana de 12 meses.
def moda_sin_otro(s):
    s = s[(s != "Otro tipo") & s.notna()]
    return s.mode().iloc[0] if len(s) else "Otro tipo"
moda12 = win.groupby("idpozo").tipopozo.agg(moda_sin_otro)
tipo = fila0.tipopozo.where(fila0.tipopozo.notna() & (fila0.tipopozo != "Otro tipo"), moda12)
R["tipo_primer_mes"] = fila0.tipopozo.value_counts(dropna=False).to_dict()
R["tipo_resuelto_por_moda"] = int((fila0.tipopozo.isna() | (fila0.tipopozo == "Otro tipo")).sum())
R["tipo_vs_moda_discrepa"] = int((fila0.tipopozo.dropna()[fila0.tipopozo.dropna() != "Otro tipo"]
                                  != moda12.reindex(fila0.tipopozo.dropna()[fila0.tipopozo.dropna() != "Otro tipo"].index)).sum())

# R-D3: operadora y área = las del primer mes con petróleo; nombres unificados
pozos = pd.DataFrame({
    "sigla": fila0.sigla, "ym0": fila0.ym0.astype(int), "tipopozo": tipo,
    "empresa_declarada": fila0.empresa,
    "operadora": fila0.empresa.map(lambda e: OPERADORA_CANONICA.get(e, e)),
    "area": fila0.areapermisoconcesion,
    "x": fila0.coordenadax, "y": fila0.coordenaday,
})
pozos["anio0"] = pozos.ym0 // 12
R["empresas_renombradas_pozos"] = int((pozos.operadora != pozos.empresa_declarada).sum())

# Ventana de 12 meses: completa en el rango de datos, filas faltantes, meses en cero
pozos["ventana_en_rango"] = pozos.ym0 + 11 <= ULTIMO_YM
filas_v = win.groupby("idpozo").size()
pozos["meses_presentes"] = filas_v.reindex(pozos.index).fillna(0).astype(int)
pozos["meses_cero"] = win.assign(z=win.prod_pet <= 0).groupby("idpozo").z.sum().reindex(pozos.index).fillna(0).astype(int)
faltan = win.groupby("idpozo").ym.agg(lambda s: sorted(set(range(int(s.min()), int(s.min()) + 12)) - set(s)))
pozos["meses_faltantes"] = faltan.reindex(pozos.index).map(lambda l: ";".join(ym_txt(v) for v in l if v <= ULTIMO_YM) if isinstance(l, list) else "")
R["neg_pet_total"] = int((p.prod_pet < 0).sum()); R["neg_gas_total"] = int((p.prod_gas < 0).sum())
R["neg_pet_vm"] = int((vm.prod_pet < 0).sum())
R["tef_mayor31_total"] = int((p.tef > 31).sum()); R["tef_mayor31_ventanas_vm"] = int((win.tef > 31).sum())
R["rectificado_vm_filas"] = int((vm.rectificado == "t").sum())
R["rectificado_ventanas_vm"] = int((win.rectificado == "t").sum())
# Mes sin declarar por una operadora entera (hallazgo de la auditoría)
a, b, c = (set(vm[vm.ym == m].idpozo) for m in (2024*12+7, 2024*12+8, 2024*12+9))
huecos = vm[vm.idpozo.isin((a & c) - b) & (vm.ym == 2024*12+7)]
R["hueco_2024_09_pozos"] = len((a & c) - b)
R["hueco_2024_09_empresas"] = huecos.empresa.value_counts().to_dict()
R["coord_invertidas"] = p[p.coordenadax > -50][["idpozo", "formacion"]].drop_duplicates().to_dict("records")

# %% [markdown]
# ## 2. Fractura: Vaca Muerta, duplicados, fechas y refracturas

# %%
fv = f[f.formacion_productiva == "vaca muerta"].copy()
R["fr_vm_filas"], R["fr_vm_pozos"] = len(fv), fv.idpozo.nunique()
R["fr_vm_cuencas"] = fv.cuenca.value_counts().to_dict()
R["fr_vm_multi_pozos"] = int((fv.idpozo.value_counts() > 1).sum())
R["fr_vm_multi_filas"] = int(fv.idpozo.value_counts()[lambda s: s > 1].sum())
fv["arena_t"] = fv.arena_bombeada_nacional_tn + fv.arena_bombeada_importada_tn
DISENO = ["longitud_rama_horizontal_m", "cantidad_fracturas", "tipo_terminacion", "arena_bombeada_nacional_tn",
          "arena_bombeada_importada_tn", "agua_inyectada_m3", "presion_maxima_psi",
          "potencia_equipos_fractura_hp", "fecha_inicio_fractura", "fecha_fin_fractura"]

# R-F1: duplicados exactos en diseño y fechas -> uno solo
n0 = len(fv); fv = fv.drop_duplicates(["idpozo"] + DISENO, keep="last"); R["F1_eliminadas"] = n0 - len(fv)
# R-F2: misma fecha de inicio -> recarga; se queda la carga más reciente (fecha_data)
n0 = len(fv)
fv = fv.sort_values("fecha_data").drop_duplicates(["idpozo", "fecha_inicio_fractura"], keep="last")
R["F2_eliminadas"] = n0 - len(fv)

# R-F3: fechas. No son variables de entrada; solo sirven para ubicar la fractura en el tiempo.
corte = pd.Timestamp("2026-10-30")      # última carga del archivo
R["F3_fecha_futura"] = fv[(fv.fecha_inicio_fractura > corte) | (fv.fecha_fin_fractura > corte)][["idpozo", "sigla"]].to_dict("records")
R["F3_fin_antes_inicio"] = int((fv.fecha_fin_fractura < fv.fecha_inicio_fractura).sum())
ini = fv[["fecha_inicio_fractura", "fecha_fin_fractura"]].where(lambda d: d <= corte).min(axis=1)
fv["ym_frac"] = ini.dt.year * 12 + ini.dt.month - 1

# R-F4: registros que empiezan más de 1 mes después del primer mes con petróleo = posteriores
fv["ym0"] = fv.idpozo.map(ym0)
fv["posterior"] = fv.ym_frac > fv.ym0 + TOL_FRACTURA_MESES
prev = fv[~fv.posterior & fv.ym0.notna()]
R["F4_registros_posteriores"] = int((fv.posterior & fv.ym0.notna()).sum())
R["F4_refracturas_pozo_con_previa"] = int(fv[fv.posterior].idpozo.isin(prev.idpozo).sum())
# R-F5: varios registros previos a la producción = partes de una misma terminación -> se agregan
agg = prev.groupby("idpozo").agg(
    n_registros=("idpozo", "size"),
    rama_m=("longitud_rama_horizontal_m", "max"), etapas=("cantidad_fracturas", "sum"),
    arena_t=("arena_t", "sum"), agua_m3=("agua_inyectada_m3", "sum"),
    presion_psi=("presion_maxima_psi", "max"), potencia_hp=("potencia_equipos_fractura_hp", "max"),
    tipo_terminacion=("tipo_terminacion", "first"), ym_frac=("ym_frac", "min"),
    empresa_fractura=("empresa_informante", "first"))
R["F5_pozos_agregados"] = int((agg.n_registros > 1).sum())
R["F5_detalle"] = prev[prev.idpozo.isin(agg.index[agg.n_registros > 1])][["idpozo", "sigla", "cantidad_fracturas", "fecha_inicio_fractura"]].astype(str).to_dict("records")
agg["meses_frac_a_prod"] = agg.index.map(ym0) - agg.ym_frac

# %% [markdown]
# ## 3. Unión por `idpozo` y embudo de la población

# %%
P = pozos.join(agg, how="left")
P["posterior_solo"] = P.index.isin(fv[fv.posterior].idpozo) & P.n_registros.isna()
P["con_h"] = P.sigla.str.contains(r"\(h\)", regex=True)
motivo = pd.Series("", index=P.index)
def excluir(cond, texto):
    m = (motivo == "") & cond; motivo[m] = texto; return int(m.sum())
emb = [("Pozos de Vaca Muerta con producción de petróleo", len(P))]
emb.append(("– no petrolíferos (R-D2)", excluir(P.tipopozo != "Petrolífero", "no petrolifero")))
emb.append(("– primera producción fuera de 2016–2025 (R-D4)", excluir(~P.anio0.between(ANIO_MIN, ANIO_MAX), "fuera de 2016-2025")))
emb.append(("– sin 12 meses dentro del rango de datos (R-D5)", excluir(~P.ventana_en_rango, "ventana incompleta")))
emb.append(("– sin registro de fractura de Vaca Muerta (R-F0)", excluir(P.n_registros.isna() & ~P.posterior_solo, "sin fractura")))
emb.append(("– fractura solo posterior a la primera producción (R-F4)", excluir(P.posterior_solo, "fractura posterior")))
emb.append(("– rama 0 sin «(h)»: no horizontal (R-P1)", excluir((P.rama_m.fillna(0) <= 0) & ~P.con_h, "no horizontal (rama 0)")))
emb.append(("– rama 0 con «(h)»: rama faltante (R-P2)", excluir((P.rama_m.fillna(0) <= 0) & P.con_h, "rama faltante")))
emb.append(("– rama menor que 500 m (R-P1)", excluir(P.rama_m < RAMA_MIN_M, "rama < 500 m")))
P["motivo_exclusion"] = motivo
P["incluido"] = motivo == ""
emb.append(("= Población auditada", int(P.incluido.sum())))
embudo = pd.DataFrame(emb, columns=["paso", "pozos"])
print(embudo.to_string(index=False))
R["excl_rama_faltante_empresas"] = P[P.motivo_exclusion == "rama faltante"].operadora.value_counts().to_dict()
R["excl_rama_faltante_anios"] = P[P.motivo_exclusion == "rama faltante"].anio0.value_counts().sort_index().to_dict()
R["excl_posterior"] = P[P.motivo_exclusion == "fractura posterior"][["sigla", "anio0"]].reset_index().to_dict("records")
R["excl_rama_corta"] = P[P.motivo_exclusion == "rama < 500 m"][["sigla", "anio0", "rama_m"]].reset_index().to_dict("records")

# %% [markdown]
# ## 4. Plausibilidad de las variables de diseño (fuera de rango -> faltante)

# %%
Q = P[P.incluido].copy()
Q["particion"] = Q.anio0.map(PARTICION)
Q["espaciado_m"] = Q.rama_m / Q.etapas
Q["arena_t_m"] = Q.arena_t / Q.rama_m
Q["agua_m3_m"] = Q.agua_m3 / Q.rama_m
marcas = {}
for var, base in [("espaciado_m", "etapas"), ("arena_t_m", "arena_t"), ("agua_m3_m", "agua_m3"),
                  ("presion_psi", "presion_psi"), ("potencia_hp", "potencia_hp")]:
    lo, hi = PLAUS[var]
    fuera = Q[var].isna() | (Q[var] < lo) | (Q[var] > hi) | (Q[base] <= 0)
    marcas[base] = fuera
    Q[f"{base}_marcado"] = fuera
plaus = pd.DataFrame({b: m.groupby(Q.particion).sum() for b, m in marcas.items()}).T
plaus["total"] = plaus.sum(axis=1)
plaus = plaus[["entrenamiento", "validacion", "prueba", "total"]]
R["potencia_marcada_empresas"] = Q[Q.potencia_hp_marcado].operadora.value_counts().to_dict()
win_q = win[win.idpozo.isin(Q.index)]
R["cambia_operadora_en_ventana"] = int((win_q.assign(o=win_q.empresa.map(lambda e: OPERADORA_CANONICA.get(e, e)))
                                         .groupby("idpozo").o.nunique() > 1).sum())
R["nulos_diseno_poblacion"] = Q[["rama_m", "etapas", "arena_t", "agua_m3", "presion_psi", "potencia_hp",
                                 "tipo_terminacion"]].isna().sum().to_dict()
R["poblacion_con_registros_agregados"] = int((Q.n_registros > 1).sum())
R["poblacion_con_refractura_descartada"] = int(Q.index.isin(fv[fv.posterior].idpozo).sum())
R["coord_fuera_caja"] = int((~Q.x.between(-71.5, -66) | ~Q.y.between(-41, -34)).sum())
print(plaus)

# %% [markdown]
# ## 5. Banderas (no excluyen) y conteos finales

# %%
Q["mes_faltante_imputable"] = Q.meses_presentes == 11
Q["arranque_irregular"] = Q.meses_cero >= ARRANQUE_IRREGULAR_CEROS
Q["frac_mas_24m_antes"] = Q.meses_frac_a_prod > 24
R["faltantes_por_mes"] = Q[Q.meses_presentes < 12].meses_faltantes.value_counts().to_dict()
R["faltantes_por_particion"] = Q[Q.meses_presentes < 12].particion.value_counts().to_dict()
R["meses_presentes_dist"] = Q.meses_presentes.value_counts().to_dict()
R["ceros_dist"] = Q.meses_cero.value_counts().sort_index().to_dict()
R["arranque_irregular_por_particion"] = Q[Q.arranque_irregular].particion.value_counts().to_dict()
R["frac24_por_particion"] = Q[Q.frac_mas_24m_antes].particion.value_counts().to_dict()
R["lag_frac_prod"] = Q.meses_frac_a_prod.describe(percentiles=[.05, .5, .95]).round(1).to_dict()

conteo_anio = Q.groupby("anio0").agg(pozos=("sigla", "size"), operadoras=("operadora", "nunique"),
                                      areas=("area", "nunique"),
                                      ypf=("operadora", lambda s: (s == "YPF S.A.").mean() * 100),
                                      rama_mediana=("rama_m", "median"), etapas_mediana=("etapas", "median"),
                                      arena_mediana=("arena_t", "median")).round(1)
conteo_anio["particion"] = conteo_anio.index.map(PARTICION)
part = Q.groupby("particion").size().reindex(["entrenamiento", "validacion", "prueba"])
R["particion"] = part.to_dict()
R["ypf_pct"] = round((Q.operadora == "YPF S.A.").mean() * 100, 1)
R["n_operadoras"], R["n_areas"] = Q.operadora.nunique(), Q.area.nunique()
R["operadoras"] = Q.operadora.value_counts().to_dict()
R["tipo_terminacion"] = Q.tipo_terminacion.value_counts().to_dict()
R["mes_2025_max"] = ym_txt(Q[Q.anio0 == 2025].ym0.max())
p95 = Q[Q.particion == "entrenamiento"].rama_m.quantile(0.95)
R["rama_p95_entrenamiento"] = round(p95, 0)
R["rama_max_entrenamiento"] = round(Q[Q.particion == "entrenamiento"].rama_m.max(), 0)
R["pct_prueba_rama_mayor_p95"] = round((Q[Q.particion == "prueba"].rama_m > p95).mean() * 100, 1)
R["pct_prueba_rama_mayor_max"] = round((Q[Q.particion == "prueba"].rama_m > R["rama_max_entrenamiento"]).mean() * 100, 1)
R["pct_valid_rama_mayor_p95"] = round((Q[Q.particion == "validacion"].rama_m > p95).mean() * 100, 1)
print(conteo_anio)

# %% [markdown]
# ## 6. ¿Los pozos anteriores a 2016 con rama 0 son otra población?

# %%
pet = P[(P.tipopozo == "Petrolífero") & P.n_registros.notna()].copy()
pre = pet.groupby("anio0").agg(pozos=("sigla", "size"),
                                rama0_pct=("rama_m", lambda s: (s.fillna(0) <= 0).mean() * 100),
                                con_h_pct=("con_h", lambda s: s.mean() * 100),
                                etapas_mediana=("etapas", "median"),
                                rama_mediana_si_mayor0=("rama_m", lambda s: s[s > 0].median())).round(1)
pre = pre[pre.index >= 2011]
print(pre)

# %% Guardar
embudo.to_csv(OUT / "02_embudo.csv", index=False)
conteo_anio.to_csv(OUT / "02_conteos_por_anio.csv")
plaus.to_csv(OUT / "02_plausibilidad.csv")
pre.to_csv(OUT / "02_pre2016.csv")
cols = ["sigla", "operadora", "empresa_declarada", "area", "anio0", "tipopozo", "incluido", "motivo_exclusion",
        "n_registros", "meses_presentes", "meses_faltantes", "meses_cero"]
lista = P[cols].copy()
lista["particion"] = lista.anio0.map(PARTICION)
for c in ["etapas_marcado", "arena_t_marcado", "agua_m3_marcado", "presion_psi_marcado", "potencia_hp_marcado",
          "mes_faltante_imputable", "arranque_irregular", "frac_mas_24m_antes"]:
    lista[c] = Q[c].reindex(lista.index)
lista.rename(columns={"anio0": "anio_primera_produccion"}).to_csv(OUT / "02_pozos_auditoria.csv", index_label="idpozo")
(OUT / "02_resultados.json").write_text(json.dumps(R, ensure_ascii=False, indent=1, default=str))
print("Archivos en", OUT)
