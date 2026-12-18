"""
Etapa 11 — Prototipo: servicio web (FastAPI) para Hugging Face Spaces
TFI Vaca Muerta — Lucila Moreno (código generado con IA, Claude; ver declaración en README.md)

Rutas:
  GET  /           información del servicio
  GET  /salud      estado, versiones y tiempo de ajuste
  GET  /opciones   áreas, operadoras y tipos de terminación válidos, con su cantidad de pozos
  POST /estimar    diseño de un pozo -> Q12 estimado (referencia por área (a) y TabPFN (a))
  GET  /docs       formulario interactivo para probar el servicio (lo genera FastAPI)

Si la variable de entorno API_TOKEN está definida (secreto del Space), /opciones y /estimar
exigen el encabezado «X-API-Key» con ese valor. n8n lo envía en cada llamada.
"""
import os
import platform
from contextlib import asynccontextmanager
from importlib.metadata import PackageNotFoundError, version

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from modelo import EntradaInvalida, Prototipo, sha256, DATOS

ESTADO = {}


@asynccontextmanager
async def lifespan(app):
    ESTADO["prototipo"] = Prototipo()      # ajusta TabPFN (5 semillas) al arrancar
    yield


app = FastAPI(title="TFI Vaca Muerta — estimación de Q12", version="1.0", lifespan=lifespan,
              description="Petróleo de los primeros 12 meses (m³) de un pozo horizontal nuevo de "
                          "Vaca Muerta. Prototipo académico de la Diplomatura en IA (FI–UNCuyo).")


def verificar_token(x_api_key: str | None = Header(default=None)):
    token = os.environ.get("API_TOKEN")
    if token and x_api_key != token:
        raise HTTPException(status_code=401, detail="Falta el encabezado X-API-Key o no es válido.")


class Pozo(BaseModel):
    area: str = Field(..., description="Área o concesión, por ejemplo «LOMA CAMPANA»")
    rama_m: float = Field(..., description="Longitud de la rama horizontal, en metros")
    etapas: float | None = Field(None, description="Cantidad de etapas de fractura")
    arena_t: float | None = Field(None, description="Arena de sostén total, en toneladas")
    agua_m3: float | None = Field(None, description="Agua inyectada total, en m³")
    presion_psi: float | None = Field(None, description="Presión máxima de fractura, en psi")
    operadora: str | None = Field(None, description="Operadora, por ejemplo «YPF»")
    tipo_terminacion: str | None = Field(None, description="Tapón disparo, Punzado, Camisas y punzados, Camisas deslizables")
    x_lon: float | None = Field(None, description="Longitud de la boca del pozo (grados, negativa)")
    y_lat: float | None = Field(None, description="Latitud de la boca del pozo (grados, negativa)")
    anio: int | None = Field(None, description="Año de puesta en producción (por defecto 2026)")

    model_config = {"json_schema_extra": {"examples": [{
        "area": "LOMA CAMPANA", "rama_m": 3000, "etapas": 48, "arena_t": 9000,
        "agua_m3": 60000, "presion_psi": 11000, "operadora": "YPF", "tipo_terminacion": "Tapón disparo"}]}}


def _v(paquete):
    try:
        return version(paquete)
    except PackageNotFoundError:
        return None


@app.get("/")
def inicio():
    return {"servicio": "TFI Vaca Muerta — estimación de Q12", "documentacion": "/docs",
            "rutas": ["/salud", "/opciones", "/estimar"]}


@app.get("/salud")
def salud():
    p = ESTADO.get("prototipo")
    return {"listo": p is not None,
            "pozos_entrenamiento": None if p is None else len(p.d),
            "pozos_ajuste_tabpfn": None if p is None else len(p.ajuste),
            "segundos_ajuste_tabpfn": None if p is None else p.segundos_ajuste,
            "sha256_datos": sha256(DATOS),
            "versiones": {"python": platform.python_version(), "tabpfn": _v("tabpfn"),
                          "torch": _v("torch"), "scikit-learn": _v("scikit-learn"),
                          "pandas": _v("pandas"), "numpy": _v("numpy")}}


@app.get("/opciones", dependencies=[Depends(verificar_token)])
def opciones():
    return ESTADO["prototipo"].opciones()


@app.post("/estimar", dependencies=[Depends(verificar_token)])
def estimar(pozo: Pozo):
    try:
        return ESTADO["prototipo"].estimar(pozo.model_dump())
    except EntradaInvalida as err:
        raise HTTPException(status_code=422, detail=str(err))
