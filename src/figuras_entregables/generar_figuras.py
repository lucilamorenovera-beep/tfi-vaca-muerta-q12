"""Genera las figuras agregadas a los entregables de las etapas 1–6 (16/11/2026).
Uso (desde la carpeta vm/):  python src/figuras_entregables/generar_figuras.py
Verifica las huellas de los originales y de la tabla antes de leer. Los Q12 de prueba se borran al leer la tabla."""
import runpy
from pathlib import Path
aqui = Path(__file__).resolve().parent
for s in ["e01_fuentes.py", "e02_auditoria.py", "e03_pipeline.py", "e04_e05.py", "e06_ridge.py"]:
    print("→", s); runpy.run_path(str(aqui / s), run_name="__main__")
