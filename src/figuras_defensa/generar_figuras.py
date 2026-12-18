"""Genera las 11 figuras de defensa de las etapas 1–5 en vm/informe/figuras/.
Uso (desde la carpeta vm/):  python src/figuras_defensa/generar_figuras.py"""
import runpy
from pathlib import Path
aqui = Path(__file__).resolve().parent
for s in ["f01_esquema_pozo.py", "f02_union.py", "f03_f09_f10.py", "f04_linea_tiempo.py",
          "f05_que_se_sabe.py", "f06_particion.py", "f07_f08_f11.py"]:
    print("→", s); runpy.run_path(str(aqui / s), run_name="__main__")
