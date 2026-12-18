"""
Etapa 8 — Random Forest (forma b: log(Q12 / rama) × rama), evaluación en validación 2023
TFI Vaca Muerta — Lucila Moreno (código generado con IA, Claude; ver declaración en 08_seleccion.md)

Mismo modelo y misma lista congelada que la etapa 7 (diseño §6.3: n_estimators = 500;
max_features ∈ {0,33; 0,6} × min_samples_leaf ∈ {1; 5; 10}; semillas 0 a 4, §6.4), con la forma
(b) del objetivo (§3.2): el bosque predice la producción por metro y se multiplica por la rama.
Los hiperparámetros se eligen de nuevo para la forma (b), con los mismos pliegues 2021 y 2022.

Necesita random_forest.csv (etapa 7) para comparar con la forma (a) (P2).
Archivos de salida con el prefijo «random_forest_b».

Uso:  python src/08_random_forest_b.py     (desde la carpeta vm/, o con VM_BASE=<ruta a vm>)
"""
import importlib.util
from pathlib import Path

from sklearn.ensemble import RandomForestRegressor

_spec = importlib.util.spec_from_file_location("comun8", Path(__file__).with_name("08_comun.py"))
comun = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(comun)

GRILLA = [{"max_features": mf, "min_samples_leaf": msl} for mf in (0.33, 0.6) for msl in (1, 5, 10)]


def crear_estimador(params, semilla):
    return RandomForestRegressor(n_estimators=500, random_state=semilla, n_jobs=-1, **params)


if __name__ == "__main__":
    comun.correr_arbol_b("random_forest (b)", "random_forest_b", "random_forest (a)",
                         crear_estimador, GRILLA)
