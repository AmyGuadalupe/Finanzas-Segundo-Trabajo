import json
import pytest
from pathlib import Path
from collections import Counter

DASH = Path(__file__).resolve().parents[1]
DOC = json.loads((DASH / "config/documentos.json").read_text(encoding="utf-8"))
CONT = json.loads((DASH / "config/contenido_secciones.json").read_text(encoding="utf-8"))

def test_nombres_descarga():
    assert DOC["productos"]["journal"]["nombre_descarga_pdf"] == "Amy Pamela Guadalupe Cordova - JOURNAL.pdf"
    for k, d in DOC["productos"].items():
        if "ruta_pdf" in d:
            if k != "journal":
                assert d["nombre_descarga_pdf"] == Path(d["ruta_pdf"]).name
            assert d["nombre_descarga_zip"] == Path(d["ruta_zip"]).name
    for a in DOC["articulos"]:
        for clave, d in a["documentos"].items():
            esperado = Path(d["ruta_repositorio"]).name
            if clave == "traduccion_es":
                esperado = esperado.replace("-only-translated.pdf", "_Traduccion_ES.pdf")
            assert d["nombre_descarga"] == esperado

def test_contenidos_completos():
    for sec in ("introduccion", "marco_teorico", "discusion", "conclusiones", "antecedentes", "metodos", "resultados"):
        assert CONT[sec]
        assert all(b["texto"].strip() and b["origen"] in ("journal", "proyecto") for b in CONT[sec])
        assert all("#cite(" not in b["texto"] and "@fig:" not in b["texto"] for b in CONT[sec])
    assert "$$" in CONT["marco_teorico"][2]["texto"]

def test_treinta_antecedentes_cinco_lineas():
    cuenta = Counter(a["eje_tematico"] for a in DOC["articulos"])
    assert sorted(cuenta.values()) == [2, 4, 6, 8, 10]
    assert set(cuenta) == {b["titulo"] for b in CONT["antecedentes"]}
    for a in DOC["articulos"]:
        assert all(a[k] for k in ("objetivo", "datos_metodologia", "resultados", "aporte", "referencia_apa"))
        assert len(a["documentos"]) == 4


def test_titulos_en_espanol_y_colab():
    from urllib.parse import unquote, urlsplit
    assert all(a["titulo_es"].strip() for a in DOC["articulos"])
    p = json.loads((DASH / "config/portal.json").read_text(encoding="utf-8"))
    ruta = unquote(urlsplit(p["colab_url"]).path.split("/blob/" + DOC["commit_fuente"] + "/")[1])
    assert (DASH.parent / ruta).is_file()

def test_lineas_visibles_y_navegables():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(DASH / "app.py"), default_timeout=120)
    at.query_params["v"] = "s1"; at.query_params["sec"] = "antecedentes"
    at.run()
    assert not at.exception
    texto = "\n".join(str(m.value) for m in at.markdown)
    assert all(b["titulo"] in texto and b["texto"] in texto for b in CONT["antecedentes"])
    assert not any((b.key or "").startswith("linea_") for b in at.button)
    at.multiselect(key="b_eje").set_value([CONT["antecedentes"][0]["titulo"]]).run()
    assert not at.exception
    ids = {a["id"] for a in DOC["articulos"] if a["eje_tematico"] == CONT["antecedentes"][0]["titulo"]}
    fichas = [b for b in at.button if (b.key or "").startswith("a_A")]
    assert fichas and all(b.key[2:] in ids for b in fichas)
    primera = fichas[0].key[2:]
    fichas[0].click().run()
    assert not at.exception
    assert at.query_params["art"] in ([primera], primera)
    assert not any(b.key in ("p_menu", "f_volver_arriba") for b in at.button)
    assert at.button(key="f_volver")
    descargas = [e.proto.label for e in at.get("download_button")]
    assert len(descargas) == 4
    assert all(x.startswith("Descargar ") for x in descargas)
    assert not any("Abrir" in str(e.proto.label) for e in at.get("link_button"))


@pytest.mark.parametrize("sec", ["introduccion", "marco", "antecedentes", "metodos", "resultados", "discusion", "conclusiones"])
def test_siete_secciones_sin_textos_provisionales(sec):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(DASH / "app.py"), default_timeout=120)
    at.query_params["v"] = "s1"; at.query_params["sec"] = sec
    at.run()
    assert not at.exception
    assert not any("Este apartado se incorporará desde el journal definitivo" in str(m.value) for m in at.markdown)

def test_editorial_y_sjr_reportados():
    assert all(a["editorial"] and float(a["sjr_2025_reportado"]) > 0 for a in DOC["articulos"])
    assert all(not a["cuartil_verificado"] for a in DOC["articulos"])
    assert DOC["productos"]["paquete_general"]["estado"] == "disponible"
