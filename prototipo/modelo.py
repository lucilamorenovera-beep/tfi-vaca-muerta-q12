"""
Etapa 11 — Prototipo: lógica del modelo final
TFI Vaca Muerta — Lucila Moreno (código generado con IA, Claude; ver declaración en README.md)

Recibe el diseño de un pozo horizontal nuevo de Vaca Muerta y devuelve el Q12 estimado
(petróleo de los primeros 12 meses, m³) con los dos modelos de la prueba 2024–2025:

  * referencia por área (a): el modelo elegido por la regla de selección (etapa 8);
  * TabPFN (a): el modelo secundario de la prueba (decisión con el tutor del 19/11/2026).
    Mostrarlo en el prototipo es una decisión posterior a ver la prueba (se declara).

Modelo final (decisión del 17/11/2026): mismos modelos, forma del objetivo e hiperparámetros
que en la etapa 8, ajustados con TODOS los pozos 2016–2025. No se elige nada nuevo y no tiene
prueba propia: su error esperado es el que midió la prueba 2024–2025 (etapa 9).

El preprocesamiento y el envoltorio de TabPFN son copia de src/07_comun.py (AgruparRaras),
src/08_comun.py (preprocesador_crudo) y src/08_tabpfn.py (TabPFNv2), para que el servicio no
dependa de la carpeta src/. Combinación de las cinco semillas (adenda 02, §5, se decide en la
etapa 11): mediana de las cinco predicciones en m³; se informa también el rango.
"""
from __future__ import annotations

import difflib
import hashlib
import time
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
DATOS = AQUI / "datos" / "pozos_2016_2025.csv"

NUMERICAS = ["x_lon", "y_lat", "rama_m", "etapas", "arena_t", "agua_m3", "presion_psi",
             "etapas_por_1000m", "arena_t_m", "agua_m3_m", "anio_primera_produccion"]
CATEGORICAS = ["area", "operadora", "tipo_terminacion"]
ENTRADAS = NUMERICAS + CATEGORICAS
SEMILLAS = [0, 1, 2, 3, 4]
MIN_POZOS_CATEGORIA = 10        # diseño §4.3: categorías con < 10 pozos -> «otras»
UMBRAL_RESPALDO = 5             # diseño §6.1: áreas con < 5 pozos -> mediana general
RAMA_MINIMA = 500               # auditoría: rama < 500 m se excluye
RAMA_MAX_PRUEBA = 4477.0        # rama máxima de 2016–2023 (etapa 10, §5.3)

# Reglas de plausibilidad de la auditoría (etapa 2): fuera de rango -> faltante
RANGOS = {
    "espaciado_m": (20, 300),       # rama / etapas
    "arena_t_m": (0.3, 10),
    "agua_m3_m": (3, 100),
    "presion_psi": (5000, 20000),
}

# Cifras verificadas de las etapas 9 y 10 (ESTADO_ETAPAS.md)
ERROR_ESPERADO = {
    "fuente": "prueba 2024–2025 (619 pozos), etapas 9 y 10 del TFI",
    "mae_m3_referencia_a": 13087,
    "mae_m3_tabpfn_a": 10488,
    "pozos_tipicos": {
        "definicion": "YPF, rama 2000–4000 m, área con al menos 5 pozos previos, sin meses parados",
        "mae_m3_tabpfn_a": 8815, "dentro_25pct_tabpfn_a": 0.57,
        "mae_m3_referencia_a": 11221, "dentro_25pct_referencia_a": 0.48,
    },
    "advertencia": ("El modelo final se reentrenó con 2016–2025 y no tiene prueba propia: "
                    "su error esperado es el medido en la prueba 2024–2025. Todos los modelos "
                    "comprimen hacia el medio: subestiman los pozos muy productivos y "
                    "sobrestiman los poco productivos."),
}


# ---------------------------------------------------------------------------------------
# Preprocesamiento y TabPFN (copias de src/07_comun.py, src/08_comun.py y src/08_tabpfn.py)
# ---------------------------------------------------------------------------------------
def _clases_sklearn():
    from sklearn.base import BaseEstimator, RegressorMixin, TransformerMixin
    from sklearn.compose import ColumnTransformer
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import OrdinalEncoder

    class AgruparRaras(BaseEstimator, TransformerMixin):
        """Categorías con < min_pozos en el ajuste -> «otras»; categorías nuevas -> «otras»."""

        def __init__(self, min_pozos=MIN_POZOS_CATEGORIA):
            self.min_pozos = min_pozos

        def fit(self, X, y=None):
            X = pd.DataFrame(X)
            self.columnas_ = list(X.columns)
            self.frecuentes_ = {c: set(X[c].value_counts()[lambda s: s >= self.min_pozos].index)
                                for c in X.columns}
            return self

        def transform(self, X):
            X = pd.DataFrame(X, columns=self.columnas_).copy()
            for c in self.columnas_:
                X[c] = X[c].where(X[c].isin(self.frecuentes_[c]), "otras")
            return X

        def get_feature_names_out(self, input_features=None):
            return np.array(self.columnas_)

    class TabPFNv2(BaseEstimator, RegressorMixin):
        """Codifica las categóricas como enteros e indica a TabPFN cuáles son categóricas."""

        def __init__(self, random_state=0):
            self.random_state = random_state

        def fit(self, X, y):
            from tabpfn import TabPFNRegressor
            from tabpfn.constants import ModelVersion
            X = pd.DataFrame(X)
            self.cols_ = list(X.columns)
            self.cat_idx_ = [self.cols_.index(c) for c in CATEGORICAS]
            self.enc_ = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=np.nan,
                                       encoded_missing_value=np.nan).fit(X[CATEGORICAS].astype(str))
            self.modelo_ = TabPFNRegressor.create_default_for_version(
                ModelVersion.V2, random_state=self.random_state,
                categorical_features_indices=self.cat_idx_)
            self.modelo_.fit(self._num(X), np.asarray(y))
            return self

        def _num(self, X):
            X = pd.DataFrame(X, columns=self.cols_).copy()
            X[CATEGORICAS] = self.enc_.transform(X[CATEGORICAS].astype(str))
            return X.astype(float).values

        def predict(self, X):
            return np.asarray(self.modelo_.predict(self._num(X), output_type="median"), dtype=float)

    def preprocesador_crudo():
        ct = ColumnTransformer([("num", "passthrough", NUMERICAS),
                                ("cat", AgruparRaras(), CATEGORICAS)],
                               verbose_feature_names_out=False)
        return ct.set_output(transform="pandas")

    def crear_pipeline(semilla, estimador=None):
        est = estimador(semilla) if estimador else TabPFNv2(random_state=semilla)
        return Pipeline([("prep", preprocesador_crudo()), ("modelo", est)])

    return crear_pipeline


# ---------------------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------------------
def _normalizar(texto) -> str:
    s = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    return " ".join(s.upper().replace(".", " ").replace(",", " ").split())


def sha256(ruta: Path) -> str:
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def leer_datos(ruta: Path = DATOS) -> pd.DataFrame:
    huella = ruta.with_suffix(".sha256")
    if huella.exists():
        esperada = huella.read_text().split()[0]
        if sha256(ruta) != esperada:
            raise RuntimeError(f"La huella de {ruta.name} no coincide con {huella.name}")
    return pd.read_csv(ruta, encoding="utf-8-sig")


class EntradaInvalida(ValueError):
    pass


# ---------------------------------------------------------------------------------------
# Prototipo
# ---------------------------------------------------------------------------------------
class Prototipo:
    """Modelo final: referencia por área (a) y TabPFN (a) con 2016–2025."""

    def __init__(self, datos: pd.DataFrame | None = None, usar_tabpfn: bool = True,
                 estimador=None, anios=(2016, 2025)):
        d = leer_datos() if datos is None else datos.copy()
        d = d[d["anio_primera_produccion"].between(*anios)].reset_index(drop=True)
        self.d = d
        self.anios = (int(d["anio_primera_produccion"].min()), int(d["anio_primera_produccion"].max()))

        # Referencia por área (a): mediana de Q12 por área con todos los pozos (diseño §6.1)
        self.n_area = d.groupby("area")["q12_m3"].size()
        self.mediana_area = d.groupby("area")["q12_m3"].median()
        self.mediana_general = float(d["q12_m3"].median())

        # Coordenadas típicas de cada área (si el usuario no da la ubicación)
        self.coord_area = d.groupby("area")[["x_lon", "y_lat"]].median()

        # Ajuste de TabPFN: sin los pozos con arranque irregular (adenda 01)
        aj = ~d["arranque_irregular"].astype(bool)
        self.ajuste = d[aj].reset_index(drop=True)
        self.rama_max = float(self.ajuste["rama_m"].max())
        self.frecuentes = {c: set(self.ajuste[c].value_counts()[lambda s: s >= MIN_POZOS_CATEGORIA].index)
                           for c in CATEGORICAS}

        self.indices = {c: {_normalizar(v): v for v in d[c].dropna().unique()} for c in CATEGORICAS}

        self.modelos = []
        self.segundos_ajuste = None
        if usar_tabpfn:
            crear = _clases_sklearn()
            t0 = time.time()
            y = np.log(self.ajuste["q12_m3"].values)          # forma (a): log(Q12)
            for s in SEMILLAS:
                m = crear(s, estimador)
                m.fit(self.ajuste[ENTRADAS], y)
                self.modelos.append(m)
            self.segundos_ajuste = round(time.time() - t0, 1)

    # ---- opciones válidas ---------------------------------------------------------------
    def opciones(self) -> dict:
        areas = [{"area": a, "pozos": int(n), "agrupada_como_otras_en_tabpfn": a not in self.frecuentes["area"],
                  "referencia_usa_respaldo": int(n) < UMBRAL_RESPALDO}
                 for a, n in self.n_area.sort_values(ascending=False).items()]
        ops = self.d["operadora"].value_counts()
        tipos = self.d["tipo_terminacion"].value_counts()
        return {
            "areas": areas,
            "operadoras": [{"operadora": o, "pozos": int(n)} for o, n in ops.items()],
            "tipos_terminacion": [{"tipo_terminacion": t, "pozos": int(n)} for t, n in tipos.items()],
            "rangos_plausibles": {"rama_m_minima": RAMA_MINIMA, **{k: list(v) for k, v in RANGOS.items()}},
            "rama_max_entrenamiento_m": self.rama_max,
            "anios_entrenamiento": list(self.anios),
            "pozos_entrenamiento": int(len(self.d)),
        }

    # ---- búsqueda de categorías -----------------------------------------------------------
    def _buscar(self, columna, valor):
        """Devuelve (valor_oficial o None, sugerencias)."""
        if valor is None or str(valor).strip() == "":
            return None, []
        idx = self.indices[columna]
        clave = _normalizar(valor)
        if clave in idx:
            return idx[clave], []
        contiene = [v for k, v in idx.items() if clave in k or k in clave]
        if len(contiene) == 1:
            return contiene[0], []
        parecidas = difflib.get_close_matches(clave, list(idx), n=3, cutoff=0.75)
        if len(parecidas) == 1 and not contiene:
            return idx[parecidas[0]], []
        sugerencias = sorted(set(contiene) | {idx[p] for p in parecidas})
        return None, sugerencias

    # ---- estimación -------------------------------------------------------------------
    def estimar(self, entrada: dict) -> dict:
        avisos = []
        e = {k: (None if v is None or (isinstance(v, float) and np.isnan(v)) else v)
             for k, v in entrada.items()}

        rama = e.get("rama_m")
        if rama is None:
            raise EntradaInvalida("Falta la longitud de la rama horizontal (rama_m, en metros).")
        rama = float(rama)
        if rama < RAMA_MINIMA:
            raise EntradaInvalida(f"La rama ({rama:.0f} m) es menor que {RAMA_MINIMA} m: el modelo es "
                                  "solo para pozos horizontales (la auditoría excluye esos pozos).")

        # Área
        area_txt = e.get("area")
        if area_txt is None:
            raise EntradaInvalida("Falta el área (concesión) del pozo.")
        area, sug = self._buscar("area", area_txt)
        if area is None and sug:
            raise EntradaInvalida(f"El área «{area_txt}» es ambigua o no existe en los datos. "
                                  f"¿Quiso decir: {', '.join(sug)}?")
        area_usada = area if area is not None else str(area_txt).strip().upper()
        n_area = int(self.n_area.get(area, 0)) if area is not None else 0
        if n_area == 0:
            avisos.append(f"El área «{area_usada}» no tiene pozos previos en los datos 2016–2025: "
                          "la referencia usa la mediana general y TabPFN la trata como «otras». "
                          "La etapa 10 encontró que en áreas nuevas el modelo no sirve.")
        elif n_area < UMBRAL_RESPALDO:
            avisos.append(f"El área tiene solo {n_area} pozo(s) previos (< {UMBRAL_RESPALDO}): "
                          "la referencia usa la mediana general de todos los pozos.")
        elif area not in self.frecuentes["area"]:
            avisos.append(f"El área tiene {n_area} pozos (< {MIN_POZOS_CATEGORIA}): TabPFN la agrupa como «otras».")

        # Operadora y tipo de terminación (opcionales)
        cats = {"area": area_usada}
        for col, nombre in [("operadora", "la operadora"), ("tipo_terminacion", "el tipo de terminación")]:
            txt = e.get(col)
            val, sug = self._buscar(col, txt)
            if txt is not None and val is None:
                if sug:
                    raise EntradaInvalida(f"{nombre[0].upper() + nombre[1:]} «{txt}» no se reconoce en los datos. "
                                          f"¿Quiso decir: {', '.join(sug)}?")
                avisos.append(f"{nombre[0].upper() + nombre[1:]} «{txt}» no aparece en los datos: TabPFN lo agrupa como «otras».")
                val = str(txt).strip().upper()
            elif val is None:
                avisos.append(f"No se indicó {nombre}: TabPFN lo trata como dato faltante.")
            elif val not in self.frecuentes[col]:
                avisos.append(f"{nombre[0].upper() + nombre[1:]} «{val}» tiene menos de {MIN_POZOS_CATEGORIA} pozos: TabPFN lo agrupa como «otras».")
            cats[col] = val
        if cats.get("operadora") not in (None, "YPF S.A."):
            avisos.append("La operadora no es YPF: en la prueba, los modelos acertaron peor fuera de YPF "
                          "(los datos están dominados por YPF, 62 % de los pozos).")

        # Variables de diseño, con las reglas de plausibilidad de la auditoría
        num = {k: (None if e.get(k) is None else float(e.get(k)))
               for k in ["etapas", "arena_t", "agua_m3", "presion_psi", "x_lon", "y_lat"]}
        if num["etapas"] is not None:
            esp = rama / num["etapas"] if num["etapas"] > 0 else np.inf
            if not RANGOS["espaciado_m"][0] <= esp <= RANGOS["espaciado_m"][1]:
                avisos.append(f"Espaciado entre etapas de {esp:.0f} m fuera de 20–300 m: las etapas se tratan como faltantes.")
                num["etapas"] = None
        for k, clave in [("arena_t", "arena_t_m"), ("agua_m3", "agua_m3_m")]:
            if num[k] is not None:
                inten = num[k] / rama
                lo, hi = RANGOS[clave]
                if not lo <= inten <= hi:
                    avisos.append(f"{clave} = {inten:.2f} fuera de {lo}–{hi}: se trata como faltante.")
                    num[k] = None
        if num["presion_psi"] is not None and not RANGOS["presion_psi"][0] <= num["presion_psi"] <= RANGOS["presion_psi"][1]:
            avisos.append("Presión máxima fuera de 5000–20.000 psi: se trata como faltante.")
            num["presion_psi"] = None
        faltan = [k for k in ["etapas", "arena_t", "agua_m3", "presion_psi"] if num[k] is None]
        if faltan:
            avisos.append(f"Datos faltantes ({', '.join(faltan)}): TabPFN estima con lo que hay, con más incertidumbre.")

        if num["x_lon"] is None or num["y_lat"] is None:
            if area is not None and area in self.coord_area.index:
                num["x_lon"], num["y_lat"] = (float(v) for v in self.coord_area.loc[area])
                avisos.append("No se dio la ubicación: se usan las coordenadas medianas de los pozos del área.")
            else:
                num["x_lon"] = num["y_lat"] = None
                avisos.append("Sin ubicación ni área conocida: las coordenadas quedan como faltantes.")

        anio = int(e.get("anio") or 2026)
        if anio > self.anios[1]:
            avisos.append(f"El año {anio} es posterior a los datos ({self.anios[0]}–{self.anios[1]}): "
                          "el modelo no conoce cambios tecnológicos posteriores a 2025.")

        if rama > self.rama_max:
            avisos.append(f"La rama ({rama:.0f} m) supera la máxima de los datos ({self.rama_max:.0f} m): "
                          "TabPFN no extrapola bien. En la prueba, las ramas fuera de rango tuvieron un error del doble.")
        elif rama > RAMA_MAX_PRUEBA:
            avisos.append(f"Rama mayor que {RAMA_MAX_PRUEBA:.0f} m: hay pocos pozos así en los datos y en la prueba "
                          "(9 pozos) el error fue aproximadamente el doble.")

        fila = {**num, "rama_m": rama, "anio_primera_produccion": anio, **cats}
        fila["etapas_por_1000m"] = None if num["etapas"] is None else num["etapas"] / rama * 1000
        fila["arena_t_m"] = None if num["arena_t"] is None else num["arena_t"] / rama
        fila["agua_m3_m"] = None if num["agua_m3"] is None else num["agua_m3"] / rama
        X = pd.DataFrame([fila])[ENTRADAS]
        X[NUMERICAS] = X[NUMERICAS].astype(float)
        X[CATEGORICAS] = X[CATEGORICAS].astype(object)

        # Referencia por área (a)
        if n_area >= UMBRAL_RESPALDO:
            ref = {"q12_m3": round(float(self.mediana_area[area]), 1),
                   "metodo": f"mediana de Q12 de los {n_area} pozos del área (2016–2025)"}
        else:
            ref = {"q12_m3": round(self.mediana_general, 1),
                   "metodo": f"respaldo: mediana general de los {len(self.d)} pozos (el área tiene {n_area} < {UMBRAL_RESPALDO})"}
        ref["modelo_elegido_por_la_regla"] = True

        res = {"referencia_por_area_a": ref}
        if self.modelos:
            preds = np.array([float(np.exp(m.predict(X)[0])) for m in self.modelos])
            res["tabpfn_a"] = {"q12_m3": round(float(np.median(preds)), 1),
                               "rango_semillas_m3": [round(float(preds.min()), 1), round(float(preds.max()), 1)],
                               "semillas": len(preds),
                               "metodo": "TabPFN v2, objetivo log(Q12), mediana de 5 semillas",
                               "modelo_elegido_por_la_regla": False}

        res["q12_por_metro_m3_m"] = {k: round(v["q12_m3"] / rama, 2) for k, v in
                                    [("referencia_por_area_a", ref), *([("tabpfn_a", res["tabpfn_a"])] if self.modelos else [])]}
        res["entrada_usada"] = {k: (None if (isinstance(v, float) and np.isnan(v)) else
                                   (round(v, 4) if isinstance(v, float) else v)) for k, v in fila.items()}
        res["avisos"] = avisos
        res["error_esperado"] = ERROR_ESPERADO
        res["nota"] = ("Estimación para planificación con supervisión humana. No sirve para optimizar el "
                       "diseño de fractura ni para justificar más arena o agua: el modelo aprende asociaciones, "
                       "no efectos causales.")
        return res
