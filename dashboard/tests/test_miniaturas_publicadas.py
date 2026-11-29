"""Verifica las vistas previas contra los documentos originales."""
import hashlib
import json
from pathlib import Path
from PIL import Image

DASH = Path(__file__).resolve().parents[1]
CFG = json.loads((DASH / "config/documentos.json").read_text(encoding="utf-8"))
MAN = json.loads((DASH / "assets/miniaturas/manifest.json").read_text(encoding="utf-8"))

def test_miniaturas_catalogo():
    esperadas = {d["miniatura"]: d["ruta_pdf"] for d in CFG["productos"].values() if "ruta_pdf" in d}
    for a in CFG["articulos"]:
        assert a["miniatura"] == a["documentos"]["poster_pdf"]["miniatura"]
        for k in ("poster_pdf", "articulo_en", "traduccion_es"):
            d = a["documentos"][k]
            esperadas[d["miniatura"]] = d["ruta_repositorio"]
    assert len(esperadas) == len(MAN) == 94
    assert esperadas == {m["miniatura"]: m["ruta_pdf"] for m in MAN}

def test_integridad_imagenes_y_pdf():
    for m in MAN:
        p = DASH / m["miniatura"]
        assert hashlib.sha256(p.read_bytes()).hexdigest() == m["sha256_imagen"]
        assert hashlib.sha256((DASH.parent / m["ruta_pdf"]).read_bytes()).hexdigest() == m["sha256_pdf"]
        with Image.open(p) as im:
            assert im.size == (m["ancho"], m["alto"])
            im.verify()
        assert m["pagina"] == 1
    with Image.open(DASH / "assets/escudo_uncp.png") as im:
        im.verify()
