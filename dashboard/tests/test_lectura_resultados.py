from pathlib import Path
import sys
import pandas as pd
import pytest

AQUI = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AQUI))
from lectura_resultados import frecuencia_historica, hallazgos_oficiales, figura_frecuencia, figura_mapa_mensual


def test_frecuencia_estricta_y_monedas():
    d = pd.DataFrame({'moneda':['PEN','PEN','USD','USD'], 'tipo':['Deuda']*4,
                      'rent_mes':[-.01,0,.01,-.02], 'rent_original':[.01,.02,.03,.04]})
    r = frecuencia_historica(d, 'tratada', 0).set_index('moneda')
    assert r.loc['PEN','bajo'] == 1 and r.loc['USD','bajo'] == 1
    assert (r.frecuencia == 50).all()
    assert (frecuencia_historica(d, 'original', 0).frecuencia == 0).all()
    assert frecuencia_historica(d, 'tratada', 1).bajo.sum() == 3


def test_no_mezcla_tipo_y_moneda():
    d = pd.DataFrame({'moneda':['PEN','USD','PEN'], 'tipo':['Deuda','Deuda','Acciones'], 'rent_mes':[-.1,.1,.2]})
    t = frecuencia_historica(d,'tratada',0)
    assert len(t)==3 and t.n.sum()==3
    assert t.bajo.sum()==1
    f=figura_frecuencia(t,0,dict(rejilla='#ddd',superficie='#fff',texto='#111'))
    assert len(f.data)==2
    assert all(trace.orientation=='h' for trace in f.data)


def test_oficial_descriptivo_y_holm():
    t2=pd.DataFrame({'moneda':['PEN','PEN','USD'],'tipo':['A','B','C'],'sharpe_mediana':[.2,.1,-.2],'unidades':[2,3,4]})
    t3=pd.DataFrame({'variable':['var_tc'],'coeficiente':[-.3],'p_valor':[.008],'ic95_inf':[-.5],'ic95_sup':[-.1],'r2':[.07]})
    t14=pd.DataFrame({'p_holm':[.029,.05,.047,1]})
    mejores, tc, c = hallazgos_oficiales(t2,t3,t14)
    assert mejores==[('PEN','A',.2,2),('USD','C',-.2,4)]
    assert tc['coeficiente']==-.3 and len(c)==2
    assert hallazgos_oficiales(None,None,None)==([],None,None)


def test_archivos_oficiales_del_repositorio():
    rutas=list(AQUI.parent.glob('*/3_Base_de_datos*/salidas/tabla2_riesgo_rentabilidad_por_tipo.csv'))
    if not rutas:
        pytest.skip('Tablas oficiales no disponibles en este entorno')
    s=rutas[0].parent
    t2,t3,t14=[pd.read_csv(s/n) for n in ['tabla2_riesgo_rentabilidad_por_tipo.csv','tabla3_modelo_principal.csv','tabla14_contrastes_tipo.csv']]
    m,tc,c=hallazgos_oficiales(t2,t3,t14)
    assert {x[0] for x in m}=={'PEN','USD'}
    assert all(x[1]=='Acciones' for x in m)
    assert tc['coeficiente']==pytest.approx(-.3425405998)
    assert len(c)==2 and set(c.tipo)=={'Flexibles'}


def test_mapa_mensual_separa_monedas_y_conserva_huecos():
    import numpy as np
    cat = pd.DataFrame({'moneda':['PEN','PEN','USD'], 'tipo':['Deuda','Acciones','Deuda'],
                        'mes':['2020-01','2020-02','2020-01'], 'rent':[.01,-.02,.03], 'series':[5,2,7]})
    f = figura_mapa_mensual(cat, dict(superficie='#fff',texto='#111'))
    assert len(f.data)==2
    assert np.isnan(f.data[0].z).sum()==2
    assert f.data[1].z[0][0]==3
    assert f.layout.coloraxis.cmin==-3 and f.layout.coloraxis.cmax==3
