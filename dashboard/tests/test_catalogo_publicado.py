"""Verifica catálogo y rutas contra el checkout, sin consultar la red."""
import json
from pathlib import Path
from urllib.parse import unquote, urlsplit

DASH = Path(__file__).resolve().parents[1]
ROOT = DASH.parent
CFG = json.loads((DASH / 'config/documentos.json').read_text(encoding='utf-8'))


def test_catalogo_128_documentos():
    records = []
    for a in CFG['articulos']:
        assert set(a['documentos']) == {'articulo_en', 'traduccion_es', 'poster_pdf', 'proyecto_zip'}
        for d in a['documentos'].values():
            records.append((d['ruta_repositorio'], d['descarga_url']))
    for d in CFG['productos'].values():
        if 'ruta_pdf' in d:
            records.extend([(d['ruta_pdf'], d['descarga_pdf_url']), (d['ruta_zip'], d['proyecto_zip_url'])])
    assert len(records) == len({r for r, _ in records}) == 128
    assert sum(p.endswith('.pdf') for p, _ in records) == 94
    assert sum(p.endswith('.zip') for p, _ in records) == 34
    for path, link in records:
        assert (ROOT / path).is_file(), path
        assert unquote(urlsplit(link).path) == '/AmyGuadalupe/Finanzas-Segundo-Trabajo/' + CFG['commit_fuente'] + '/' + path


def test_tres_carpetas():
    assert len(CFG['carpetas']) == 3
    for d in CFG['carpetas']:
        p = unquote(urlsplit(d['url']).path.split('/tree/' + CFG['commit_fuente'] + '/')[1])
        assert (ROOT / p).is_dir(), p
