"""Compila el artículo Typst a PDF (requiere `pip install typst` o la CLI de Typst).

Uso (desde la raíz del repositorio):
    python paper/tools/build_assets.py   # regenera tablas y figuras desde los CSV
    python paper/build.py                # paper/main.typ → paper/main.pdf
Equivalente con la CLI oficial:  typst compile paper/main.typ paper/main.pdf
"""

from pathlib import Path

import typst

ROOT = Path(__file__).resolve().parents[1]
typst.compile(str(ROOT / "paper" / "main.typ"), output=str(ROOT / "paper" / "main.pdf"), root=str(ROOT))
print("paper/main.pdf actualizado")
