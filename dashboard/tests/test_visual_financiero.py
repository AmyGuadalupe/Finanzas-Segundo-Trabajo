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


def tabla(nombre):
    rutas=list(AQUI.parent.glob('*/3_Base_de_datos*/salidas/'+nombre+'.csv'))
    if not rutas:
        pytest.skip('Tablas oficiales no disponibles')
    return pd.read_csv(rutas[0])


def test_comparacion_oficial_reproduce_tres_medidas_por_moneda():
    t=tabla('tabla2_riesgo_rentabilidad_por_tipo')
    for p in gr.PALETAS.values():
        f=vf.figura_comparacion_oficial(t,p)
        assert len(f.data)==6
        for i,m in enumerate(['PEN','USD']):
            for j,(c,k) in enumerate([('rent_mediana',100),('vol_mediana',100),('sharpe_mediana',1)]):
                tr=f.data[i*3+j]
                esperados=t[t.moneda.eq(m)].set_index('tipo').loc[list(tr.y),c]*k
                np.testing.assert_allclose(tr.x,esperados)
        assert f.to_json()


def test_contrastes_utilizan_holm_e_intervalos_originales():
    t=tabla('tabla14_contrastes_tipo')
    f=vf.figura_contrastes(t,gr.PALETAS['light'])
    assert sum(len(x.x) for x in f.data)==len(t)
    assert len(f.data[0].x)==2
    for tr in f.data:
        d=t.assign(etiqueta=t.moneda+' · '+t.tipo).set_index('etiqueta').loc[list(tr.y)]
        np.testing.assert_allclose(tr.x,d.diferencia_media_pp)
        np.testing.assert_allclose(np.asarray(tr.x)+np.asarray(tr.error_x.array),d.ic95_sup_pp)
        np.testing.assert_allclose(np.asarray(tr.x)-np.asarray(tr.error_x.arrayminus),d.ic95_inf_pp)
        np.testing.assert_array_equal(np.asarray(tr.customdata)[:,0],d.p_holm)
    assert f.to_json()


def test_animacion_reproduce_datos_y_respeta_reducir():
    p=gr.PALETAS['light']
    d=pd.DataFrame({'fecha':pd.to_datetime(['2024-01-01','2024-02-01','2024-03-01']*2),'mes':['2024-01','2024-02','2024-03']*2,'tipo':['Acciones']*3+['Deuda']*3,'moneda':['PEN']*3+['USD']*3,'indice':[100,102,99,100,101,102],'series':[2]*6})
    original=gr.fig_acumulada(d,'categoria',p,{},'Prueba')
    assert len(vf.animar_acumulada(original,p,True).frames)==0
    anim=vf.animar_acumulada(gr.fig_acumulada(d,'categoria',p,{},'Prueba'),p)
    assert len(anim.frames)==3
    assert len(anim.layout.updatemenus[0].buttons)==2
    for i,t in enumerate(original.data):
        assert list(anim.data[i].y)==list(t.y)
        assert list(anim.frames[-1].data[i].y)==list(t.y)
        assert list(anim.frames[0].data[i].y)==[100]
        assert len(anim.frames[1].data[i].customdata)==2
    assert anim.layout.xaxis.autorange is False
    assert anim.to_json()


def test_animacion_panel_real_y_exportacion_sin_controles():
    raiz=datos.localizar_proyecto()
    panel=datos.cargar_panel(raiz)
    assert len(panel)==4026
    ind=mt.indice_acumulado(panel,'tratada','categoria')
    p=gr.PALETAS['light']
    export=gr.fig_acumulada(ind,'categoria',p,{},'Panel completo')
    anim=vf.animar_acumulada(gr.fig_acumulada(ind,'categoria',p,{},'Panel completo'),p)
    assert len(anim.frames)==62 and len(export.frames)==0
    for t,u in zip(export.data,anim.frames[-1].data):
        np.testing.assert_allclose(t.y,u.y)
    assert anim.to_json()


def test_datos_ausentes_y_contrastes_vacios():
    p=gr.PALETAS['light']
    assert len(vf.figura_comparacion_oficial(None,p).data)==0
    assert len(vf.figura_contrastes(pd.DataFrame(),p).data)==0
