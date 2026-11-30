"""Pruebas de diferenciación visual y conservación exacta de datos observados."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import pytest

AQUI = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AQUI))
import graficos as gr
import visual_financiero as vf
import metricas as mt
import datos

@pytest.fixture(scope='module')
def panel():
    return datos.cargar_panel(datos.localizar_proyecto())

@pytest.mark.parametrize('modo', ['light','dark'])
def test_estilos_distintos_y_consistentes(panel, modo):
    p=gr.PALETAS[modo]
    cat=mt.rent_mensual_categoria(panel,'tratada')
    fig=gr.fig_rent_mensual(cat,None,'categoria','tratada',p,{},'Prueba')
    estilos={}
    for tr in fig.data:
        clave=(tr.line.color,tr.line.dash,tr.marker.symbol)
        assert tr.line.width>=3 and tr.mode=='lines+markers'
        assert not tr.connectgaps
        assert len(tr.marker.size)==len(tr.x)
        if tr.name in estilos:
            assert estilos[tr.name]==clave
        estilos[tr.name]=clave
    assert len(set(estilos.values()))==len(estilos)
    assert len(set(v[0] for v in estilos.values()))==len(estilos)
    assert len(set(v[2] for v in estilos.values()))==len(estilos)


def test_cuatro_graficos_conservan_datos_en_cada_fotograma(panel):
    p=gr.PALETAS['light']
    cat=mt.rent_mensual_categoria(panel,'tratada')
    ind=mt.indice_acumulado(panel,'tratada','categoria')
    vol=mt.volatilidad_historica(panel,'tratada','categoria')
    cai=mt.caidas(ind,['tipo','moneda'])
    constructores=[(lambda:gr.fig_rent_mensual(cat,None,'categoria','tratada',p,{},'Prueba'),0),
                  (lambda:gr.fig_acumulada(ind,'categoria',p,{},'Prueba'),100),
                  (lambda:gr.fig_volatilidad(vol,'categoria',p,{},'Prueba'),0),
                  (lambda:gr.fig_caidas(cai,'categoria',p,{},'Prueba'),0)]
    for ctor,ref in constructores:
        original=ctor()
        anim=vf.animar_series(ctor(),p,referencia=ref)
        assert len(anim.frames)>1
        assert len(anim.layout.sliders[0].steps)==len(anim.frames)
        assert len(anim.layout.updatemenus[0].buttons)==2
        assert anim.layout.updatemenus[0].buttons[0].args[1]['transition']['duration']>0
        for frame in anim.frames:
            for i,tr in zip(frame.traces,frame.data):
                src=original.data[i]
                mask=pd.to_datetime(list(src.x))<=pd.Timestamp(frame.name)
                assert list(pd.to_datetime(list(tr.x)))==list(pd.to_datetime(list(src.x))[mask])
                np.testing.assert_allclose(np.asarray(tr.y,dtype=float),np.asarray(src.y,dtype=float)[mask],equal_nan=True)
                if src.customdata is not None:
                    assert len(tr.customdata)==int(mask.sum())
        for a,b in zip(original.data,anim.data):
            np.testing.assert_allclose(a.y,b.y,equal_nan=True)
        assert not original.frames
        assert anim.to_json()


def test_marcas_calidad_y_reduccion_animaciones(panel):
    p=gr.PALETAS['light']
    ids=panel.id_fondo_serie.unique()[:3]
    d=panel[panel.id_fondo_serie.isin(ids)].copy()
    # Caso de control: hay una marca de calidad independiente de la serie.
    d.loc[d.index[0],'estado_dato']='Interpolado'
    colores={x:(i,p['slots'][i]) for i,x in enumerate(ids)}
    def ctor(): return gr.fig_rent_mensual(None,d,'serie','tratada',p,colores,'Prueba')
    original=ctor(); anim=vf.animar_series(ctor(),p,referencia=0)
    assert any(t.mode=='markers' for t in original.data)
    for i,t in enumerate(original.data):
        j=list(anim.frames[-1].traces).index(i)
        np.testing.assert_allclose(t.y,anim.frames[-1].data[j].y,equal_nan=True)
        if t.mode=='markers':
            assert anim.frames[-1].data[j].mode is None
    reducido=vf.animar_series(ctor(),p,True,referencia=0)
    assert len(reducido.frames)==0 and not reducido.layout.updatemenus
    assert vf.animar_series(gr._vacio(p,'Vacío','Sin datos'),p).frames==()


def test_reproduccion_automatica_acotada_al_panel():
    js=(AQUI/'static/interaccion.js').read_text(encoding='utf-8')
    panel=(AQUI/'panel_financiero.py').read_text(encoding='utf-8')
    assert 'st-key-fm_anim_' in js and "getAttribute('data-vista') !== 's2'" in js
    assert 'animVistas.add(g)' in js and 'ioFinanciero.unobserve(g)' in js
    assert 'reducir() || D.hidden' in js and 'e.isTrusted' in js
    assert 'with st.container(key=f"fm_anim_{nombre}")' in panel
    assert 'st.session_state.get("fm_reducir", False)' in panel
    assert panel.count('animacion=True')==4
