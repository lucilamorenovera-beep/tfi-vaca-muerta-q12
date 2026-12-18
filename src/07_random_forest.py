"""
Etapa 7 — Random Forest (forma a: log(Q12)), evaluación en validación 2023
TFI Vaca Muerta — Lucila Moreno (código generado con IA, Claude; ver declaración en 07_arboles.md)

Random Forest = bagging de árboles con decorrelación (M4, Parte 5): cada árbol se entrena con
una muestra bootstrap de los pozos y en cada corte mira solo una fracción de las variables
(`max_features`); la predicción es el promedio de los 500 árboles.

Lista de hiperparámetros congelada (diseño §6.3): n_estimators = 500;
max_features ∈ {0,33; 0,6} × min_samples_leaf ∈ {1; 5; 10}. Semillas 0 a 4 (§6.4).
El flujo completo (lectura sin prueba, pliegues, validación, bootstrap, gráficos) está en
07_comun.py. Archivos de salida con el prefijo «random_forest».

Uso:  python src/07_random_forest.py     (desde la carpeta vm/, o con VM_BASE=<ruta a vm>)
"""
import importlib.util
from pathlib import Path

from sklearn.ensemble import RandomForestRegressor

_spec = importlib.util.spec_from_file_location("comun", Path(__file__).with_name("07_comun.py"))
comun = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(comun)

GRILLA = [{"max_features": mf, "min_samples_leaf": msl} for mf in (0.33, 0.6) for msl in (1, 5, 10)]


def crear_estimador(params, semilla):
    return RandomForestRegressor(n_estimators=500, random_state=semilla, n_jobs=-1, **params)


if __name__ == "__main__":
    comun.correr_modelo("random_forest (a)", "random_forest", crear_estimador, GRILLA)
