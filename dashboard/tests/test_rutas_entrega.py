"""Regresiones de localización y enlaces después de renombrar la entrega."""
import json
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

import pytest

DASH = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DASH))
import datos


def _crear_base(raiz):
    p = raiz / 'datos_procesados'
    p.mkdir(parents=True)
    (p / f'datos_procesados_{datos.CODIGO_MATRICULA}.csv').touch()
    return raiz.resolve()


def test_checkout_real_desde_otro_directorio(monkeypatch, tmp_path):
    monkeypatch.delenv('FM_PROYECTO_RAIZ', raising=False)
    monkeypatch.chdir(tmp_path)
    raiz = datos.localizar_proyecto()
    assert raiz == DASH.parent / datos.NOMBRE_GENERAL / datos.NOMBRE_CARPETA_3
    assert len(datos.cargar_panel(raiz)) == 4026


def test_nombre_exterior_distinto(monkeypatch, tmp_path):
    monkeypatch.delenv('FM_PROYECTO_RAIZ', raising=False)
    dash = tmp_path / 'dashboard'
    dash.mkdir()
    monkeypatch.setattr(datos, 'DIR_DASHBOARD', dash)
    monkeypatch.chdir(dash)
    raiz = _crear_base(tmp_path / 'entrega_renombrada' / datos.NOMBRE_CARPETA_3)
    assert datos.localizar_proyecto() == raiz


def test_rechaza_copias_ambiguas(monkeypatch, tmp_path):
    monkeypatch.delenv('FM_PROYECTO_RAIZ', raising=False)
    dash = tmp_path / 'dashboard'
    dash.mkdir()
    monkeypatch.setattr(datos, 'DIR_DASHBOARD', dash)
    monkeypatch.chdir(dash)
    for n in ('copia_a', 'copia_b'):
        _crear_base(tmp_path / n / datos.NOMBRE_CARPETA_3)
    with pytest.raises(datos.ErrorDatos, match='varias carpetas'):
        datos.localizar_proyecto()


def test_enlaces_commit_correcto_y_rutas_existentes():
    cfg = json.loads((DASH / 'config/documentos.json').read_text())
    portal = json.loads((DASH / 'config/portal.json').read_text())
    ref = cfg['commit_fuente']
    assert ref != '8c1c6ec20f7afba75234006cb4cff9ddeac7e727'
    def visitar(obj):
        if isinstance(obj, dict):
            for v in obj.values():
                yield from visitar(v)
        elif isinstance(obj, list):
            for v in obj:
                yield from visitar(v)
        elif isinstance(obj, str) and obj.startswith('https://'):
            u = urlsplit(obj)
            if 'AmyGuadalupe/Finanzas-Segundo-Trabajo/' in u.path and datos.NOMBRE_GENERAL in u.path:
                prefijo, ruta = unquote(u.path).split('/' + ref + '/', 1)
                assert (DASH.parent / ruta).exists(), obj
                yield ruta
    rutas = list(visitar(cfg)) + list(visitar(portal))
    assert len(set(r for r in rutas if r.endswith(('.pdf', '.zip')))) == 128
    assert any(r.endswith('00_pipeline_colab.ipynb') for r in rutas)
